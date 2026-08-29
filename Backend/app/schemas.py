from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=200)
    max_results: int = Field(default=8, ge=1, le=20)


class PaperItem(BaseModel):
    id: str
    title: str
    authors: list[str]
    published: str
    url: str
    abstract: str
    problem: str
    method: str
    results: str
    contribution: str
    score: float
    cluster: int | None = None


class ClusterSummary(BaseModel):
    id: int
    name: str
    size: int
    keywords: list[str]
    paper_ids: list[str]


class LandscapeNode(BaseModel):
    id: str
    label: str
    type: str
    cluster: int | None = None
    x: float
    y: float


class LandscapeLink(BaseModel):
    source: str
    target: str
    value: float = 1.0


class ResearchResponse(BaseModel):
    topic: str
    generated_at: str
    source: str
    total_papers: int
    papers: list[PaperItem]
    clusters: list[ClusterSummary]
    landscape: dict[str, list[dict[str, Any]]]
