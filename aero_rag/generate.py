"""Turn retrieved chunks into a cited answer.

With Ollama available, a local LLM writes the answer grounded in the retrieved
context and is instructed to cite sources. Without Ollama, we fall back to an
*extractive* answer (return the most relevant passage). Either way the user sees
which documents the answer came from — citations are not optional.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from aero_rag.config import Config, config
from aero_rag.retriever import RetrievedChunk

SYSTEM_PROMPT = (
    "You are an aerospace engineering assistant. Answer the question using ONLY the "
    "provided context passages. Be concise and technical. Cite the source document(s) "
    "you used in square brackets, e.g. [rocket_engine.md]. If the context does not "
    "contain the answer, say you don't have enough information."
)


@dataclass
class AnswerResult:
    answer: str
    sources: List[str]
    used_llm: bool

    def to_dict(self) -> dict:
        return {"answer": self.answer, "sources": self.sources, "used_llm": self.used_llm}


def _format_context(retrieved: List[RetrievedChunk]) -> str:
    blocks = []
    for r in retrieved:
        blocks.append(f"[{r.chunk.source}] (from '{r.chunk.title}')\n{r.chunk.text}")
    return "\n\n---\n\n".join(blocks)


def generate_answer(
    question: str,
    retrieved: List[RetrievedChunk],
    cfg: Config = config,
    use_llm: bool = True,
) -> AnswerResult:
    sources = list(dict.fromkeys(r.chunk.source for r in retrieved))  # unique, ordered
    if not retrieved:
        return AnswerResult("I don't have enough information to answer that.", [], False)

    if use_llm:
        try:
            return _llm_answer(question, retrieved, sources, cfg)
        except Exception:
            pass  # fall through to extractive

    # Extractive fallback: the most relevant passage, trimmed.
    top = retrieved[0].chunk
    snippet = top.text.strip()
    if len(snippet) > 700:
        snippet = snippet[:700].rsplit(" ", 1)[0] + " ..."
    answer = f"{snippet}\n\n(Extractive answer — top passage from [{top.source}].)"
    return AnswerResult(answer, sources, used_llm=False)


def _llm_answer(question, retrieved, sources, cfg) -> AnswerResult:
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_ollama import ChatOllama

    llm = ChatOllama(model=cfg.chat_model, base_url=cfg.ollama_base_url, temperature=0.0)
    context = _format_context(retrieved)
    msg = f"Question: {question}\n\nContext:\n{context}"
    resp = llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=msg)])
    return AnswerResult(resp.content.strip(), sources, used_llm=True)
