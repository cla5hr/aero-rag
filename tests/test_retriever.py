from aero_rag.config import config
from aero_rag.ingest import load_chunks
from aero_rag.retriever import TfidfRetriever


def test_tfidf_retrieves_relevant_doc():
    chunks = load_chunks(config)
    r = TfidfRetriever(chunks)
    results = r.query("What is specific impulse?", k=4)
    assert results
    sources = {res.chunk.source for res in results}
    assert "specific_impulse.md" in sources
    # scores should be sorted descending
    scores = [res.score for res in results]
    assert scores == sorted(scores, reverse=True)


def test_k_limits_results():
    chunks = load_chunks(config)
    r = TfidfRetriever(chunks)
    assert len(r.query("rocket nozzle", k=2)) == 2
