"""Aerospace RAG Assistant.

A retrieval-augmented question-answering system over an aerospace document corpus,
with a built-in evaluation harness (Hit@k / MRR / Recall@k) so retrieval quality is
measured, not assumed. Runs fully offline with a TF-IDF retriever, or with local
Ollama embeddings for dense semantic search.
"""

__version__ = "0.1.0"
