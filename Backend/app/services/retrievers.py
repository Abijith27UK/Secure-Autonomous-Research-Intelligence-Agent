from __future__ import annotations

from typing import Any, Protocol

import arxiv


PaperCandidate = dict[str, Any]


class PaperRetriever(Protocol):
    def retrieve(self, topic: str, max_results: int) -> list[PaperCandidate]: ...


class ArxivRetriever:
    """Retrieves normalized candidate records from arXiv without ranking them."""

    def __init__(self, client: arxiv.Client | None = None) -> None:
        self.client = client or arxiv.Client()

    def retrieve(self, topic: str, max_results: int) -> list[PaperCandidate]:
        search = arxiv.Search(
            query=topic,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance,
            sort_order=arxiv.SortOrder.Descending,
        )
        return [
            {
                "id": result.entry_id.split("abs/")[-1],
                "title": result.title,
                "authors": [author.name for author in result.authors],
                "published": result.published.strftime("%Y-%m-%d"),
                "url": result.entry_id,
                "abstract": result.summary.strip(),
            }
            for result in self.client.results(search)
        ]
