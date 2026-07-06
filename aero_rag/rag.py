"""High-level RAG pipeline tying retrieval and generation together."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from aero_rag.config import Config, config
from aero_rag.generate import generate_answer
from aero_rag.retriever import BaseRetriever, RetrievedChunk, build_retriever


@dataclass
class RAGResult:
    question: str
    answer: str
    sources: List[str]
    used_llm: bool
    contexts: List[Dict]

    def to_dict(self) -> Dict:
        return {
            "question": self.question,
            "answer": self.answer,
            "sources": self.sources,
            "used_llm": self.used_llm,
            "contexts": self.contexts,
        }


class RAGPipeline:
    def __init__(self, retriever: BaseRetriever, cfg: Config = config):
        self.retriever = retriever
        self.cfg = cfg

    @classmethod
    def build(cls, cfg: Config = config) -> "RAGPipeline":
        return cls(build_retriever(cfg), cfg)

    def retrieve(self, question: str, k: Optional[int] = None) -> List[RetrievedChunk]:
        return self.retriever.query(question, k or self.cfg.top_k)

    def ask(self, question: str, k: Optional[int] = None, use_llm: bool = True) -> RAGResult:
        retrieved = self.retrieve(question, k)
        ans = generate_answer(question, retrieved, self.cfg, use_llm=use_llm)
        contexts = [
            {
                "source": r.chunk.source,
                "title": r.chunk.title,
                "score": round(r.score, 4),
                "preview": r.chunk.text[:200].replace("\n", " "),
            }
            for r in retrieved
        ]
        return RAGResult(question, ans.answer, ans.sources, ans.used_llm, contexts)
