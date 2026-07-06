"""Command-line interface for the aerospace RAG assistant."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from aero_rag.config import config

app = typer.Typer(add_completion=False, help="Aerospace RAG assistant with retrieval evals.")
console = Console()


@app.command()
def ingest():
    """Load the corpus and report chunk statistics."""
    from aero_rag.ingest import load_chunks

    chunks = load_chunks(config)
    docs = sorted({c.source for c in chunks})
    console.print(f"[green]{len(docs)} documents -> {len(chunks)} chunks[/]")
    for d in docs:
        n = sum(1 for c in chunks if c.source == d)
        console.print(f"  {d}: {n} chunks")


@app.command()
def ask(
    question: str = typer.Argument(...),
    k: int = typer.Option(config.top_k),
    no_llm: bool = typer.Option(False, "--no-llm", help="Extractive answer (no Ollama)"),
):
    """Ask a question against the corpus."""
    from aero_rag.rag import RAGPipeline

    pipe = RAGPipeline.build(config)
    res = pipe.ask(question, k=k, use_llm=not no_llm)
    console.print(Panel(escape(res.answer), title="Answer", border_style="cyan"))
    t = Table(title="Retrieved sources")
    t.add_column("rank"); t.add_column("source"); t.add_column("score"); t.add_column("preview")
    for i, c in enumerate(res.contexts, 1):
        t.add_row(str(i), c["source"], f"{c['score']:.3f}", c["preview"][:60] + "...")
    console.print(t)


@app.command()
def evaluate(
    k: int = typer.Option(4),
    compare: bool = typer.Option(False, help="Also evaluate the dense retriever (needs Ollama)"),
):
    """Evaluate retrieval quality (Hit@k, MRR, Recall@k)."""
    from aero_rag.evaluate import evaluate_retriever, load_eval_set
    from aero_rag.ingest import load_chunks
    from aero_rag.retriever import DenseRetriever, TfidfRetriever

    chunks = load_chunks(config)
    questions = load_eval_set(config)

    reports = [evaluate_retriever(TfidfRetriever(chunks), questions, k=k)]
    if compare:
        try:
            reports.append(evaluate_retriever(DenseRetriever.build(chunks, config), questions, k=k))
        except Exception as exc:
            console.print(f"[yellow]Dense retriever unavailable ({exc}); showing tfidf only.[/]")

    t = Table(title=f"Retrieval evaluation (k={k}, n={len(questions)})")
    t.add_column("retriever"); t.add_column(f"Hit@{k}"); t.add_column("MRR"); t.add_column(f"Recall@{k}")
    for r in reports:
        t.add_row(r.retriever, f"{r.hit_at_k:.3f}", f"{r.mrr:.3f}", f"{r.recall_at_k:.3f}")
    console.print(t)


@app.command()
def serve(host: str = typer.Option("127.0.0.1"), port: int = typer.Option(8000)):
    """Launch the FastAPI server."""
    import uvicorn

    uvicorn.run("aero_rag.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()
