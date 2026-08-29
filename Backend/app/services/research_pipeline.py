from __future__ import annotations

import math
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.schemas import ClusterSummary, LandscapeLink, LandscapeNode, PaperItem, ResearchResponse
from app.services.rankers import EmbeddingRanker, PaperRanker, RankerUnavailableError, SentenceTransformerEmbedder, TfidfRanker
from app.services.retrievers import ArxivRetriever, PaperCandidate, PaperRetriever


logger = logging.getLogger(__name__)


class ResearchPipeline:
    def __init__(
        self,
        retriever: PaperRetriever | None = None,
        ranker: PaperRanker | None = None,
        fallback_ranker: PaperRanker | None = None,
    ) -> None:
        self.retriever = retriever or ArxivRetriever()
        self.ranker = ranker or self._ranker_from_settings()
        self.fallback_ranker = fallback_ranker or TfidfRanker()

    def run(self, topic: str, max_results: int = 8) -> ResearchResponse:
        papers = self._deduplicate_papers(self._fetch_papers(topic, max_results=max_results))
        ranked = self._rerank_by_similarity(papers, topic)
        extracted = self._extract_sections(ranked)
        clusters = self._cluster_papers(extracted)
        landscape = self._build_landscape(extracted, clusters)

        return ResearchResponse(
            topic=topic,
            generated_at=datetime.now(timezone.utc).isoformat(),
            source="arXiv + semantic ranking",
            total_papers=len(extracted),
            papers=extracted,
            clusters=clusters,
            landscape=landscape,
        )

    def _fetch_papers(self, topic: str, max_results: int) -> list[PaperCandidate]:
        return self.retriever.retrieve(topic, max_results)

    def _rerank_by_similarity(self, papers: list[PaperCandidate], topic: str) -> list[PaperCandidate]:
        try:
            return self.ranker.rank(topic, papers)
        except RankerUnavailableError as exc:
            if self.ranker is self.fallback_ranker:
                raise
            logger.warning("Configured ranker unavailable; using TF-IDF fallback: %s", exc)
            return self.fallback_ranker.rank(topic, papers)

    @staticmethod
    def _deduplicate_papers(papers: list[PaperCandidate]) -> list[PaperCandidate]:
        unique: list[PaperCandidate] = []
        seen: set[str] = set()
        for paper in papers:
            arxiv_id = str(paper.get("id", "")).strip()
            title = " ".join(str(paper.get("title", "")).casefold().split())
            identity = f"id:{arxiv_id.casefold()}" if arxiv_id else f"title:{title}"
            if identity not in seen:
                seen.add(identity)
                unique.append(paper)
        return unique

    @staticmethod
    def _ranker_from_settings() -> PaperRanker:
        if settings.research_ranker.casefold() == "embedding":
            return EmbeddingRanker(SentenceTransformerEmbedder(settings.embedding_model))
        if settings.research_ranker.casefold() != "tfidf":
            logger.warning("Unknown RESEARCH_RANKER '%s'; using TF-IDF.", settings.research_ranker)
        return TfidfRanker()

    def _extract_sections(self, papers: list[dict[str, Any]]) -> list[PaperItem]:
        extracted: list[PaperItem] = []

        for index, paper in enumerate(papers):
            text = f"{paper['title']} {paper['abstract']}"
            abstract = paper["abstract"]

            problem = self._extract_field(text, "problem", abstract, default="Identifies core limitations and open challenges in the research area.")
            method = self._extract_field(text, "method", abstract, default="Applies a principled modeling or algorithmic approach to the problem.")
            results = self._extract_field(text, "results", abstract, default="Reports measurable improvements, benchmark gains, or analytical insights.")
            contribution = self._extract_field(text, "contribution", abstract, default="Introduces a meaningful advance or synthesis relevant to the topic.")

            extracted.append(
                PaperItem(
                    id=paper["id"],
                    title=paper["title"],
                    authors=paper["authors"],
                    published=paper["published"],
                    url=paper["url"],
                    abstract=paper["abstract"],
                    problem=problem,
                    method=method,
                    results=results,
                    contribution=contribution,
                    score=float(paper.get("score", 0.0)),
                    cluster=None,
                )
            )

        return extracted

    def _extract_field(self, text: str, field_name: str, fallback_text: str, default: str) -> str:
        lower = text.lower()
        tokens = [
            f"problem",
            f"method",
            f"results",
            f"contribution",
            f"approach",
            f"findings",
            f"key insight",
            f"limitation",
        ]
        for token in tokens:
            if token in lower:
                sentinel_index = lower.find(token)
                next_tokens = lower[sentinel_index + len(token):]
                if next_tokens:
                    window = next_tokens[:220]
                    if window.strip():
                        return window.strip().capitalize() or default
        return default if fallback_text else default

    def _cluster_papers(self, papers: list[PaperItem]) -> list[ClusterSummary]:
        if not papers:
            return []

        docs = [f"{paper.title} {paper.abstract} {paper.problem} {paper.method} {paper.contribution}" for paper in papers]
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(docs)
        similarity = cosine_similarity(matrix)

        cluster_map: dict[int, set[str]] = defaultdict(set)
        cluster_index: dict[str, int] = {}

        for i in range(len(papers)):
            best_cluster = 0
            for j in range(i):
                if similarity[i][j] > 0.25:
                    best_cluster = cluster_index.get(papers[j].id, 0)
                    if best_cluster == 0:
                        best_cluster = max(cluster_map.keys(), default=0) + 1
                    cluster_map[best_cluster].add(papers[j].id)
            if i not in cluster_index:
                cluster_map.setdefault(best_cluster, set()).add(papers[i].id)
                cluster_index[papers[i].id] = best_cluster
            papers[i].cluster = cluster_index.get(papers[i].id, 0)

        clusters: list[ClusterSummary] = []
        for cluster_id, paper_ids in cluster_map.items():
            cluster_papers = [paper for paper in papers if paper.id in paper_ids]
            keywords = self._keywords_for_cluster(cluster_papers)
            clusters.append(
                ClusterSummary(
                    id=cluster_id,
                    name=f"Cluster {cluster_id + 1}",
                    size=len(cluster_papers),
                    keywords=keywords,
                    paper_ids=sorted(paper_ids),
                )
            )

        if not clusters:
            for index, paper in enumerate(papers):
                paper.cluster = index
            return [
                ClusterSummary(
                    id=index,
                    name=f"Cluster {index + 1}",
                    size=1,
                    keywords=self._keywords_for_cluster([paper]),
                    paper_ids=[paper.id],
                )
                for index, paper in enumerate(papers)
            ]

        return clusters

    def _keywords_for_cluster(self, papers: list[PaperItem]) -> list[str]:
        text = " ".join(f"{paper.title} {paper.abstract}" for paper in papers).lower()
        words = [word for word in text.split() if len(word) > 4 and word.isalpha()]
        counts: dict[str, int] = defaultdict(int)
        for word in words:
            counts[word] += 1
        ranked_words = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return [word for word, _ in ranked_words[:5]]

    def _build_landscape(self, papers: list[PaperItem], clusters: list[ClusterSummary]) -> dict[str, list[dict[str, Any]]]:
        nodes: list[LandscapeNode] = []
        links: list[LandscapeLink] = []

        max_cluster_count = max((cluster.id for cluster in clusters), default=0) + 1
        for paper in papers:
            angle = (2 * math.pi * (papers.index(paper) + 1)) / max(len(papers), 1)
            radius = 200 + ((paper.cluster if paper.cluster is not None else 0) % max_cluster_count) * 80
            nodes.append(
                LandscapeNode(
                    id=paper.id,
                    label=paper.title[:32],
                    type="paper",
                    cluster=paper.cluster,
                    x=round(300 + math.cos(angle) * radius, 2),
                    y=round(250 + math.sin(angle) * radius, 2),
                )
            )

        for paper in papers:
            nearby = [other for other in papers if other.id != paper.id and (other.cluster == paper.cluster or (paper.cluster is not None and other.cluster == paper.cluster))]
            for other in nearby[:2]:
                links.append(LandscapeLink(source=paper.id, target=other.id, value=0.8))

        return {
            "nodes": [node.model_dump() for node in nodes],
            "links": [link.model_dump() for link in links],
        }
