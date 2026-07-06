"""FastAPI service for the aerospace RAG assistant."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI

from aero_rag.config import config
from aero_rag.rag import RAGPipeline
from aero_rag.schemas import AskRequest, AskResponse

_pipeline: Optional[RAGPipeline] = None


def get_pipeline() -> RAGPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline.build(config)
    return _pipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        get_pipeline()  # build index at startup
    except Exception:
        pass
    yield


app = FastAPI(
    title="Aerospace RAG Assistant",
    description="Question answering over an aerospace document corpus, with citations.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "retriever": config.retriever}


@app.get("/corpus")
def corpus() -> dict:
    p = get_pipeline()
    docs = sorted({c.source for c in p.retriever.chunks})
    return {"documents": docs, "n_documents": len(docs), "n_chunks": len(p.retriever.chunks)}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> dict:
    result = get_pipeline().ask(req.question, k=req.k, use_llm=req.use_llm)
    return result.to_dict()


@app.get("/eval")
def eval_endpoint(k: int = 4) -> dict:
    """Run the retrieval evaluation on the current retriever."""
    from aero_rag.evaluate import evaluate_retriever, load_eval_set

    p = get_pipeline()
    report = evaluate_retriever(p.retriever, load_eval_set(config), k=k)
    d = report.to_dict()
    d.pop("per_question", None)  # keep the response compact
    return d
