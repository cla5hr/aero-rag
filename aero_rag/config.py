"""Configuration for the aerospace RAG assistant."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PACKAGE_DIR.parent


def _path(name: str, default: Path) -> Path:
    return Path(os.environ.get(name, str(default))).expanduser()


@dataclass(frozen=True)
class Config:
    # --- corpus / chunking ---
    corpus_dir: Path = _path("AERO_CORPUS_DIR", PROJECT_DIR / "corpus")
    chunk_size: int = int(os.environ.get("AERO_CHUNK_SIZE", "900"))      # characters
    chunk_overlap: int = int(os.environ.get("AERO_CHUNK_OVERLAP", "150"))

    # --- retrieval ---
    # "tfidf" works offline with zero external services; "dense" uses Ollama embeddings.
    retriever: str = os.environ.get("AERO_RETRIEVER", "tfidf")
    top_k: int = int(os.environ.get("AERO_TOP_K", "4"))

    # --- LLM (Ollama, optional) ---
    ollama_base_url: str = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    chat_model: str = os.environ.get("AERO_CHAT_MODEL", "qwen2.5-coder:7b")
    embed_model: str = os.environ.get("AERO_EMBED_MODEL", "nomic-embed-text")

    # --- paths ---
    index_dir: Path = _path("AERO_INDEX_DIR", PROJECT_DIR / ".index")
    eval_file: Path = _path("AERO_EVAL_FILE", PROJECT_DIR / "eval" / "eval_set.json")


config = Config()
