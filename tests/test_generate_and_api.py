from fastapi.testclient import TestClient

from aero_rag.api import app
from aero_rag.config import config
from aero_rag.ingest import load_chunks
from aero_rag.rag import RAGPipeline
from aero_rag.retriever import TfidfRetriever


def test_extractive_answer_offline():
    pipe = RAGPipeline(TfidfRetriever(load_chunks(config)), config)
    res = pipe.ask("What is specific impulse?", k=3, use_llm=False)
    assert res.answer
    assert res.used_llm is False
    assert res.sources
    assert res.contexts


def test_api_health_and_corpus():
    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"
    body = client.get("/corpus").json()
    assert body["n_documents"] >= 10
    assert body["n_chunks"] > 50


def test_api_ask_offline():
    client = TestClient(app)
    r = client.post("/ask", json={"question": "How does a de Laval nozzle work?", "use_llm": False})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"]
    assert any("nozzle" in s for s in body["sources"])


def test_api_ask_validation():
    client = TestClient(app)
    assert client.post("/ask", json={"question": "ab"}).status_code == 422  # too short
