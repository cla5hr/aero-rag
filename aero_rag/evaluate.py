"""Retrieval evaluation harness.

Measures how often the retriever surfaces the right document, using a labelled set
of questions. These metrics are deterministic and easy to explain (no LLM judge):

* **Hit@k**   - fraction of questions where a correct document appears in the top k.
* **MRR**     - mean reciprocal rank of the first correct document (1.0 = always first).
* **Recall@k**- fraction of all relevant documents retrieved within the top k.

Comparing retrievers (e.g. tfidf vs dense) on the same set is how you justify a
design choice with evidence instead of vibes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from aero_rag.config import Config, config
from aero_rag.retriever import BaseRetriever


@dataclass
class EvalReport:
    retriever: str
    k: int
    n_questions: int
    hit_at_k: float
    mrr: float
    recall_at_k: float
    per_question: List[Dict]

    def summary(self) -> str:
        return (
            f"[{self.retriever}] k={self.k}  Hit@{self.k}={self.hit_at_k:.3f}  "
            f"MRR={self.mrr:.3f}  Recall@{self.k}={self.recall_at_k:.3f}  "
            f"(n={self.n_questions})"
        )

    def to_dict(self) -> Dict:
        return {
            "retriever": self.retriever,
            "k": self.k,
            "n_questions": self.n_questions,
            "hit_at_k": round(self.hit_at_k, 4),
            "mrr": round(self.mrr, 4),
            "recall_at_k": round(self.recall_at_k, 4),
            "per_question": self.per_question,
        }


def load_eval_set(cfg: Config = config) -> List[Dict]:
    data = json.loads(Path(cfg.eval_file).read_text(encoding="utf-8"))
    return data["questions"]


def _ordered_unique_sources(retrieved) -> List[str]:
    seen, ordered = set(), []
    for r in retrieved:
        s = r.chunk.source
        if s not in seen:
            seen.add(s)
            ordered.append(s)
    return ordered


def evaluate_retriever(
    retriever: BaseRetriever,
    questions: List[Dict],
    k: int = 4,
) -> EvalReport:
    hits, rr_sum, recall_sum = 0, 0.0, 0.0
    per_question = []

    for item in questions:
        q = item["question"]
        relevant = set(item["relevant_sources"])
        retrieved_sources = _ordered_unique_sources(retriever.query(q, k))

        hit = any(s in relevant for s in retrieved_sources)
        rank = next((i + 1 for i, s in enumerate(retrieved_sources) if s in relevant), 0)
        rr = 1.0 / rank if rank else 0.0
        found = relevant.intersection(retrieved_sources)
        recall = len(found) / len(relevant) if relevant else 0.0

        hits += int(hit)
        rr_sum += rr
        recall_sum += recall
        per_question.append(
            {
                "question": q,
                "hit": hit,
                "rank": rank,
                "retrieved": retrieved_sources,
                "relevant": sorted(relevant),
            }
        )

    n = len(questions)
    return EvalReport(
        retriever=retriever.name,
        k=k,
        n_questions=n,
        hit_at_k=hits / n,
        mrr=rr_sum / n,
        recall_at_k=recall_sum / n,
        per_question=per_question,
    )
