"""Load the corpus and split documents into overlapping chunks.

Chunking matters for RAG: too big and retrieval is imprecise; too small and answers
lose context. We split on paragraph boundaries up to a character budget, with a small
overlap so facts spanning a boundary aren't lost.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from aero_rag.config import Config, config


@dataclass
class Chunk:
    id: str
    text: str
    source: str       # source filename (the "document")
    title: str        # human-readable doc title
    chunk_index: int


def _read_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def split_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    """Greedy paragraph packing into ~chunk_size character windows with overlap."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) > chunk_size:
                # Hard-split an overly long paragraph.
                for i in range(0, len(para), chunk_size - overlap):
                    chunks.append(para[i : i + chunk_size])
                current = ""
            else:
                current = para
    if current:
        chunks.append(current)

    # Add overlap by prefixing each chunk with the tail of the previous one.
    if overlap > 0 and len(chunks) > 1:
        overlapped = [chunks[0]]
        for prev, cur in zip(chunks, chunks[1:]):
            overlapped.append((prev[-overlap:] + "\n\n" + cur).strip())
        chunks = overlapped
    return chunks


def load_chunks(cfg: Config = config) -> List[Chunk]:
    corpus_dir = Path(cfg.corpus_dir)
    if not corpus_dir.is_dir():
        raise FileNotFoundError(
            f"Corpus directory not found: {corpus_dir}. Run scripts/build_corpus.py."
        )
    chunks: List[Chunk] = []
    for path in sorted(corpus_dir.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        title = _read_title(raw, path.stem)
        # Keep the attribution as metadata, not as retrievable/answerable text.
        text = "\n".join(
            line for line in raw.splitlines() if not line.strip().startswith("> Source")
        )
        for i, piece in enumerate(split_text(text, cfg.chunk_size, cfg.chunk_overlap)):
            chunks.append(
                Chunk(
                    id=f"{path.stem}#{i}",
                    text=piece,
                    source=path.name,
                    title=title,
                    chunk_index=i,
                )
            )
    if not chunks:
        raise RuntimeError(f"No documents found under {corpus_dir}")
    return chunks
