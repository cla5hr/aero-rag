"""Retrievers: find the chunks most relevant to a query.

Two interchangeable backends so the system runs anywhere and we can *compare* them:

* ``TfidfRetriever`` - classic keyword/term weighting (scikit-learn). No external
  service, fully deterministic, great default and baseline.
* ``DenseRetriever`` - semantic search using local Ollama embeddings
  (``nomic-embed-text``) with cosine similarity. Better at synonyms/paraphrases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np

from aero_rag.config import Config, config
from aero_rag.ingest import Chunk, load_chunks


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float


class BaseRetriever:
    name = "base"

    def __init__(self, chunks: List[Chunk]):
        self.chunks = chunks

    def query(self, text: str, k: int = 4) -> List[RetrievedChunk]:
        raise NotImplementedError

    def _top(self, scores: np.ndarray, k: int) -> List[RetrievedChunk]:
        k = min(k, len(self.chunks))
        idx = np.argsort(-scores)[:k]
        return [RetrievedChunk(self.chunks[i], float(scores[i])) for i in idx]


class TfidfRetriever(BaseRetriever):
    name = "tfidf"

    def __init__(self, chunks: List[Chunk]):
        super().__init__(chunks)
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform([c.text for c in chunks])

    def query(self, text: str, k: int = 4) -> List[RetrievedChunk]:
        from sklearn.metrics.pairwise import linear_kernel

        q = self.vectorizer.transform([text])
        scores = linear_kernel(q, self.matrix).ravel()
        return self._top(scores, k)


class DenseRetriever(BaseRetriever):
    name = "dense"

    def __init__(self, chunks: List[Chunk], embeddings: np.ndarray, cfg: Config = config):
        super().__init__(chunks)
        self.cfg = cfg
        # L2-normalise so dot product == cosine similarity.
        self.embeddings = _normalize(embeddings)

    @classmethod
    def build(cls, chunks: List[Chunk], cfg: Config = config) -> "DenseRetriever":
        embedder = _ollama_embedder(cfg)
        vecs = np.asarray(embedder.embed_documents([c.text for c in chunks]), dtype=np.float32)
        return cls(chunks, vecs, cfg)

    def query(self, text: str, k: int = 4) -> List[RetrievedChunk]:
        embedder = _ollama_embedder(self.cfg)
        q = np.asarray(embedder.embed_query(text), dtype=np.float32)
        q = q / (np.linalg.norm(q) + 1e-12)
        scores = self.embeddings @ q
        return self._top(scores, k)


def _normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    return mat / (norms + 1e-12)


def _ollama_embedder(cfg: Config):
    from langchain_ollama import OllamaEmbeddings

    return OllamaEmbeddings(model=cfg.embed_model, base_url=cfg.ollama_base_url)


def build_retriever(cfg: Config = config, chunks: Optional[List[Chunk]] = None) -> BaseRetriever:
    """Build the retriever named by ``cfg.retriever`` over the corpus."""
    chunks = chunks if chunks is not None else load_chunks(cfg)
    if cfg.retriever == "dense":
        return DenseRetriever.build(chunks, cfg)
    return TfidfRetriever(chunks)
