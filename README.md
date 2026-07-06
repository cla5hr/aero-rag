# Aerospace RAG Assistant

**Ask natural-language questions about aerospace engineering and get cited answers
from a real document corpus — with a built-in evaluation harness that *measures*
retrieval quality instead of assuming it.**

Most "chat with your docs" projects are demos with no quality measurement. The
differentiator here is **evals**: a labelled question set and Hit@k / MRR / Recall@k
metrics, so design choices (e.g. keyword vs semantic retrieval) are backed by numbers.

```
Q: "How does a de Laval nozzle accelerate exhaust to supersonic speeds?"
A: A convergent–divergent nozzle converts thermal energy into kinetic energy,
   accelerating a compressible fluid past Mach 1 at the throat ...   [de_laval_nozzle.md]
```

---

## Highlights

- **Real corpus**: 16 aerospace documents (rocket engines, propellants, nozzles,
  orbital mechanics, CFD, turbofans, the rocket equation, …) built reproducibly from
  Wikipedia (CC BY-SA 4.0).
- **Two retrievers, compared**: `tfidf` (offline, keyword) and `dense` (local Ollama
  `nomic-embed-text` embeddings, semantic). Swap with one env var.
- **Cited answers**: the LLM (local `qwen2.5-coder` via Ollama) answers grounded in
  retrieved passages and cites sources. Falls back to an **extractive** answer with no
  LLM, so it runs anywhere.
- **Evaluation harness**: `Hit@k`, `MRR`, `Recall@k` on a labelled set — measured, not
  vibes. Current TF-IDF baseline: **Hit@4 = 0.94, MRR = 0.92**.
- **FastAPI**, **CLI**, and a **Streamlit** UI (ask + live eval).

---

## Architecture

```mermaid
flowchart LR
    C[corpus/*.md] --> I[ingest\nchunk + overlap]
    I --> R{retriever}
    R -->|tfidf| T[TF-IDF cosine]
    R -->|dense| D[Ollama embeddings\ncosine]
    Q[question] --> R
    T --> G[generate answer\nLLM + citations / extractive]
    D --> G
    G --> A[cited answer]
    E[eval_set.json] -.-> EV[evaluate\nHit@k · MRR · Recall@k]
    R -.-> EV
```

The retriever is a swappable interface, which is exactly what lets the eval harness
compare `tfidf` vs `dense` on the same questions.

---

## Quickstart

```bash
git clone https://github.com/cla5hr/aero-rag.git
cd aero-rag
python -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"           # add ",llm" for Ollama dense + LLM answers
```

The corpus is committed, so you can run immediately. To rebuild it:
```bash
python scripts/build_corpus.py
```

### Ask a question
```bash
aero-rag ask "Why do rockets use multiple stages?"          # uses Ollama if available
aero-rag ask "What is specific impulse?" --no-llm           # extractive, no Ollama
```

### Measure retrieval quality
```bash
aero-rag evaluate --k 4               # TF-IDF baseline
aero-rag evaluate --k 4 --compare     # also evaluate dense (needs Ollama) — before/after
```

### Serve / UI
```bash
aero-rag serve                        # http://127.0.0.1:8000/docs
streamlit run app/dashboard.py        # ask + live evaluation tab
```

---

## Why the evaluation matters

- **Hit@k** — did a correct document appear in the top *k*? (coverage)
- **MRR** — how high did the first correct document rank? (1.0 = always first)
- **Recall@k** — what fraction of all relevant documents did we retrieve?

These metrics are **deterministic** (no LLM judge), so they're reproducible and easy
to reason about. Run `--compare` to see where semantic (dense) retrieval fixes cases
the keyword baseline misses — e.g. *"why use multiple stages?"*, where the phrasing
doesn't lexically match the source document. Every retrieval design choice in this
repo is justified by a number from this harness, not intuition.

---

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | liveness + active retriever |
| GET | `/corpus` | documents and chunk counts |
| POST | `/ask` | `{question, k?, use_llm?}` → cited answer + passages |
| GET | `/eval?k=4` | retrieval metrics on the labelled set |

---

## Configuration (env vars)

| Variable | Default | Purpose |
|----------|---------|---------|
| `AERO_RETRIEVER` | `tfidf` | `tfidf` or `dense` |
| `AERO_TOP_K` | `4` | passages retrieved |
| `AERO_CHUNK_SIZE` / `AERO_CHUNK_OVERLAP` | `900` / `150` | chunking |
| `AERO_CHAT_MODEL` | `qwen2.5-coder:7b` | answer model (Ollama) |
| `AERO_EMBED_MODEL` | `nomic-embed-text` | dense embeddings (Ollama) |

---

## Tests

```bash
pytest -q
```

Covers chunking, retrieval, the eval metrics (with a quality gate on the real corpus),
the extractive answerer, and the API — all offline (TF-IDF), so CI needs no GPU/LLM.

## Data

Corpus text is from Wikipedia (CC BY-SA 4.0); each file keeps a source/attribution
header.

## Roadmap

- Hybrid retrieval (BM25 + dense) and a cross-encoder reranker.
- Answer-quality evals (faithfulness / answer-relevancy) via an LLM judge.
- Point it at your own document set (e.g. NASA NTRS reports or company docs) by
  dropping files into `corpus/`.
