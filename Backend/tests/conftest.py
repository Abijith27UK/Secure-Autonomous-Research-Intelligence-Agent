from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from app.services.research_pipeline import ResearchPipeline


@pytest.fixture
def fixture_papers() -> list[dict[str, object]]:
    fixture_path = Path(__file__).parent / "fixtures" / "papers.json"
    return json.loads(fixture_path.read_text(encoding="utf-8"))


@pytest.fixture
def pipeline() -> ResearchPipeline:
    return ResearchPipeline()


@pytest.fixture
def analyzed_response(pipeline: ResearchPipeline, fixture_papers: list[dict[str, object]]) -> dict[str, object]:
    ranked = pipeline._rerank_by_similarity(deepcopy(fixture_papers), "retrieval augmented generation")
    papers = pipeline._extract_sections(ranked)
    clusters = pipeline._cluster_papers(papers)
    landscape = pipeline._build_landscape(papers, clusters)
    return {
        "topic": "retrieval augmented generation",
        "generated_at": "2025-01-01T00:00:00+00:00",
        "source": "arXiv + semantic ranking",
        "total_papers": len(papers),
        "papers": papers,
        "clusters": clusters,
        "landscape": landscape,
    }
