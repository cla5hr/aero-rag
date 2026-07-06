from dataclasses import dataclass

from aero_rag.config import config
from aero_rag.evaluate import evaluate_retriever, load_eval_set
from aero_rag.ingest import Chunk, load_chunks
from aero_rag.retriever import RetrievedChunk, TfidfRetriever


@dataclass
class _FakeRetriever:
    name = "fake"
    order: list  # list of source filenames to "retrieve" in order

    def query(self, text, k=4):
        chunks = [Chunk(id=s, text="", source=s, title=s, chunk_index=0) for s in self.order[:k]]
        return [RetrievedChunk(c, 1.0 - i * 0.1) for i, c in enumerate(chunks)]


def test_metrics_math():
    # Relevant doc appears at rank 2 -> hit=True, rr=0.5, recall=1/1.
    q = [{"question": "x", "relevant_sources": ["b.md"]}]
    r = evaluate_retriever(_FakeRetriever(order=["a.md", "b.md", "c.md"]), q, k=3)
    assert r.hit_at_k == 1.0
    assert abs(r.mrr - 0.5) < 1e-9
    assert r.recall_at_k == 1.0


def test_miss_when_not_in_topk():
    q = [{"question": "x", "relevant_sources": ["z.md"]}]
    r = evaluate_retriever(_FakeRetriever(order=["a.md", "b.md"]), q, k=2)
    assert r.hit_at_k == 0.0
    assert r.mrr == 0.0


def test_real_corpus_quality_gate():
    chunks = load_chunks(config)
    report = evaluate_retriever(TfidfRetriever(chunks), load_eval_set(config), k=4)
    # The TF-IDF baseline should retrieve a correct doc for the large majority.
    assert report.hit_at_k >= 0.8
    assert report.mrr >= 0.6
