"""Pydantic request/response models for the RAG API."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3)
    k: Optional[int] = Field(None, description="Number of passages to retrieve")
    use_llm: bool = Field(True, description="Use the local LLM; false = extractive answer")


class ContextItem(BaseModel):
    source: str
    title: str
    score: float
    preview: str


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: List[str]
    used_llm: bool
    contexts: List[ContextItem]
