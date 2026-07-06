from aero_rag.config import config
from aero_rag.ingest import load_chunks, split_text


def test_split_packs_paragraphs():
    text = "\n\n".join([f"Paragraph number {i} with some words." for i in range(20)])
    chunks = split_text(text, chunk_size=100, overlap=10)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)  # size + overlap budget


def test_split_handles_long_paragraph():
    text = "word " * 500  # one very long paragraph
    chunks = split_text(text, chunk_size=200, overlap=20)
    assert len(chunks) > 1


def test_load_chunks_has_sources():
    chunks = load_chunks(config)
    assert len(chunks) > 50
    assert all(c.source.endswith(".md") for c in chunks)
    assert all(c.text for c in chunks)
    # Several distinct documents present.
    assert len({c.source for c in chunks}) >= 10
