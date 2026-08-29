from __future__ import annotations

from copy import deepcopy

import numpy as np

from app.services.rankers import EmbeddingRanker, RankerUnavailableError, TfidfRanker
from app.services.research_pipeline import ResearchPipeline


class FixtureRetriever:
    def __init__(self, papers: list[dict[str, object]]) -> None:
        self.papers = papers
        self.calls: list[tuple[str, int]] = []

    def retrieve(self, topic: str, max_results: int) -> list[dict[str, object]]:
        self.calls.append((topic, max_results))
        return deepcopy(self.papers)


class ControlledEmbedder:
    def embed(self, texts: list[str]) -> np.ndarray:
        vectors = []
        for text in texts:
            if text == "retrieval augmented generation":
                vectors.append([1.0, 0.0])
            elif "Quantum" in text:
                vectors.append([0.0, 1.0])
            else:
                vectors.append([0.9, 0.1])
        return np.asarray(vectors)


class UnavailableRanker:
    def rank(self, topic: str, candidates: list[dict[str, object]]) -> list[dict[str, object]]:
        raise RankerUnavailableError("controlled unavailable embedding model")


def test_reranking_prioritizes_the_matching_fixture_paper(
    pipeline: ResearchPipeline, fixture_papers: list[dict[str, object]]
) -> None:
    ranked = pipeline._rerank_by_similarity(deepcopy(fixture_papers), "retrieval augmented generation")

    assert ranked[0]["id"] == "rag-001"
    assert ranked[0]["score"] > ranked[-1]["score"]


def test_pipeline_separates_retrieval_from_ranking(fixture_papers: list[dict[str, object]]) -> None:
    retriever = FixtureRetriever(fixture_papers)
    pipeline = ResearchPipeline(retriever=retriever, ranker=TfidfRanker())

    response = pipeline.run("retrieval augmented generation", max_results=3)

    assert retriever.calls == [("retrieval augmented generation", 3)]
    assert response.papers[0].id == "rag-001"


def test_embedding_ranker_accepts_a_deterministic_local_embedder(fixture_papers: list[dict[str, object]]) -> None:
    ranker = EmbeddingRanker(ControlledEmbedder())

    ranked = ranker.rank("retrieval augmented generation", deepcopy(fixture_papers))

    assert ranked[0]["id"] in {"rag-001", "rag-002"}
    assert ranked[-1]["id"] == "quantum-001"
    assert all(0 <= paper["score"] <= 1 for paper in ranked)


def test_deduplication_prefers_arxiv_id_then_normalized_title(fixture_papers: list[dict[str, object]]) -> None:
    duplicate_id = {**fixture_papers[0], "title": "Different title"}
    title_only = {**fixture_papers[1], "id": ""}
    duplicate_title = {**title_only, "title": "  document retrieval for grounded language generation  "}

    unique = ResearchPipeline._deduplicate_papers([*fixture_papers, duplicate_id, title_only, duplicate_title])

    assert [paper["id"] for paper in unique] == ["rag-001", "rag-002", "quantum-001", ""]


def test_unavailable_ranker_explicitly_falls_back_to_tfidf(
    fixture_papers: list[dict[str, object]]
) -> None:
    pipeline = ResearchPipeline(ranker=UnavailableRanker(), fallback_ranker=TfidfRanker())

    ranked = pipeline._rerank_by_similarity(deepcopy(fixture_papers), "retrieval augmented generation")

    assert ranked[0]["id"] == "rag-001"


def test_extraction_uses_the_existing_keyword_heuristic(
    pipeline: ResearchPipeline, fixture_papers: list[dict[str, object]]
) -> None:
    extracted = pipeline._extract_sections(deepcopy(fixture_papers))
    heuristic_paper = next(paper for paper in extracted if paper.id == "rag-001")
    fallback_paper = next(paper for paper in extracted if paper.id == "quantum-001")

    # The current extractor uses the first matching sentinel for every field; this is not LLM extraction.
    assert "retrieval systems" in heuristic_paper.problem.lower()
    assert heuristic_paper.problem == heuristic_paper.method == heuristic_paper.results == heuristic_paper.contribution
    assert fallback_paper.problem == "Identifies core limitations and open challenges in the research area."


def test_similar_fixture_papers_share_a_cluster_summary(
    pipeline: ResearchPipeline, fixture_papers: list[dict[str, object]]
) -> None:
    papers = pipeline._extract_sections(deepcopy(fixture_papers))
    clusters = pipeline._cluster_papers(papers)

    assert any({"rag-001", "rag-002"}.issubset(cluster.paper_ids) for cluster in clusters)


def test_landscape_has_valid_nodes_and_links(analyzed_response: dict[str, object]) -> None:
    papers = analyzed_response["papers"]
    landscape = analyzed_response["landscape"]
    assert isinstance(landscape, dict)

    node_ids = {node["id"] for node in landscape["nodes"]}
    assert node_ids == {paper.id for paper in papers}

    link_pairs = {(link["source"], link["target"]) for link in landscape["links"]}
    assert len(link_pairs) == len(landscape["links"])
    assert all(source in node_ids and target in node_ids and source != target for source, target in link_pairs)
