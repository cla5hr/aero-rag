"""Streamlit UI for the aerospace RAG assistant.

Run with:  streamlit run app/dashboard.py
"""

from __future__ import annotations

import streamlit as st

from aero_rag.config import config
from aero_rag.evaluate import evaluate_retriever, load_eval_set
from aero_rag.rag import RAGPipeline

st.set_page_config(page_title="Aerospace RAG Assistant", page_icon="🚀", layout="wide")
st.title("🚀 Aerospace RAG Assistant")
st.caption(
    "Ask questions about rocket propulsion, nozzles, orbital mechanics and more — "
    "answered from a real aerospace document corpus, with citations and measured "
    "retrieval quality."
)


@st.cache_resource
def _pipeline() -> RAGPipeline:
    return RAGPipeline.build(config)


pipe = _pipeline()
docs = sorted({c.source for c in pipe.retriever.chunks})

with st.sidebar:
    st.header("Corpus")
    st.metric("Documents", len(docs))
    st.metric("Chunks", len(pipe.retriever.chunks))
    st.caption(f"Retriever: `{pipe.retriever.name}`")
    with st.expander("Documents"):
        for d in docs:
            st.write("•", d)

tab_ask, tab_eval = st.tabs(["Ask", "Retrieval evaluation"])

with tab_ask:
    examples = [
        "What is specific impulse?",
        "How does a de Laval nozzle work?",
        "Why do rockets use multiple stages?",
        "What is the Tsiolkovsky rocket equation?",
    ]
    cols = st.columns(len(examples))
    picked = None
    for c, ex in zip(cols, examples):
        if c.button(ex, use_container_width=True):
            picked = ex
    q = st.text_input("Your question", value=picked or examples[0])
    use_llm = st.toggle("Use local LLM (Ollama)", value=False,
                        help="Off = extractive answer from the top passage (no Ollama needed)")
    k = st.slider("Passages to retrieve (k)", 1, 8, config.top_k)

    if st.button("Ask", type="primary"):
        res = pipe.ask(q, k=k, use_llm=use_llm)
        st.subheader("Answer")
        st.write(res.answer)
        st.caption("Sources: " + ", ".join(res.sources))
        st.subheader("Retrieved passages")
        for i, c in enumerate(res.contexts, 1):
            with st.expander(f"{i}. {c['source']}  (score {c['score']:.3f})"):
                st.write(c["preview"] + " ...")

with tab_eval:
    st.write(
        "Retrieval quality on a labelled question set. **Hit@k** = how often a correct "
        "document is in the top k. **MRR** = how high the first correct document ranks. "
        "**Recall@k** = fraction of relevant documents found."
    )
    k_eval = st.slider("k", 1, 8, 4, key="keval")
    if st.button("Run evaluation"):
        report = evaluate_retriever(pipe.retriever, load_eval_set(config), k=k_eval)
        c1, c2, c3 = st.columns(3)
        c1.metric(f"Hit@{k_eval}", f"{report.hit_at_k:.3f}")
        c2.metric("MRR", f"{report.mrr:.3f}")
        c3.metric(f"Recall@{k_eval}", f"{report.recall_at_k:.3f}")
        st.dataframe(
            [
                {"question": p["question"], "hit": p["hit"], "rank": p["rank"],
                 "retrieved": ", ".join(p["retrieved"][:3])}
                for p in report.per_question
            ],
            use_container_width=True, hide_index=True,
        )
