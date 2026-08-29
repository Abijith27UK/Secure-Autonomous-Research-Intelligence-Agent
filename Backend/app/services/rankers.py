from __future__ import annotations

from functools import lru_cache
from typing import Protocol, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.retrievers import PaperCandidate


class RankerUnavailableError(RuntimeError):
    """Raised when an optional ranker cannot be used in the current environment."""


class PaperRanker(Protocol):
    def rank(self, topic: str, candidates: list[PaperCandidate]) -> list[PaperCandidate]: ...


class TfidfRanker:
    """Deterministic lexical fallback with cosine scores in the range [0, 1]."""

    def rank(self, topic: str, candidates: list[PaperCandidate]) -> list[PaperCandidate]:
        if not candidates:
            return []

        texts = [_candidate_text(candidate) for candidate in candidates]
        matrix = TfidfVectorizer(stop_words="english").fit_transform([topic, *texts])
        similarities = cosine_similarity(matrix[0:1], matrix[1:])[0]
        return _with_scores(candidates, similarities)


class TextEmbedder(Protocol):
    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


class SentenceTransformerEmbedder:
    """Optional local embedding adapter; models are loaded once per process."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        try:
            model = self._load_model(self.model_name)
            return np.asarray(model.encode(list(texts), normalize_embeddings=True))
        except Exception as exc:
            raise RankerUnavailableError(
                f"Embedding model '{self.model_name}' is unavailable: {exc}"
            ) from exc

    @staticmethod
    @lru_cache(maxsize=4)
    def _load_model(model_name: str):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RankerUnavailableError(
                "Embedding ranking requires the optional 'sentence-transformers' package."
            ) from exc
        return SentenceTransformer(model_name)


class EmbeddingRanker:
    """Ranks title-and-abstract embeddings using normalized cosine similarity."""

    def __init__(self, embedder: TextEmbedder) -> None:
        self.embedder = embedder

    def rank(self, topic: str, candidates: list[PaperCandidate]) -> list[PaperCandidate]:
        if not candidates:
            return []

        vectors = np.asarray(self.embedder.embed([topic, *[_candidate_text(candidate) for candidate in candidates]]), dtype=float)
        if vectors.ndim != 2 or vectors.shape[0] != len(candidates) + 1:
            raise RankerUnavailableError("Embedding model returned an invalid vector matrix.")

        query_vector = vectors[0]
        document_vectors = vectors[1:]
        denominator = np.linalg.norm(document_vectors, axis=1) * np.linalg.norm(query_vector)
        raw_scores = np.divide(
            document_vectors @ query_vector,
            denominator,
            out=np.zeros(len(candidates)),
            where=denominator != 0,
        )
        normalized_scores = np.clip((raw_scores + 1) / 2, 0, 1)
        return _with_scores(candidates, normalized_scores)


def _candidate_text(candidate: PaperCandidate) -> str:
    return f"{candidate.get('title', '')} {candidate.get('abstract', '')}"


def _with_scores(candidates: list[PaperCandidate], scores: Sequence[float]) -> list[PaperCandidate]:
    scored = [{**candidate, "score": float(score)} for candidate, score in zip(candidates, scores, strict=True)]
    return sorted(scored, key=lambda candidate: candidate["score"], reverse=True)
