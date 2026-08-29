from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ResearchResponse


def test_post_research_returns_the_expected_schema(monkeypatch, analyzed_response: dict[str, object]) -> None:
    response_model = ResearchResponse(**analyzed_response)

    def fake_run(*, topic: str, max_results: int) -> ResearchResponse:
        return response_model.model_copy(update={"topic": topic})

    monkeypatch.setattr("app.main.pipeline.run", fake_run)
    client = TestClient(app)

    response = client.post("/api/research", json={"topic": "RAG", "max_results": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["topic"] == "RAG"
    assert body["total_papers"] == 3
    assert body["papers"]
    assert body["clusters"]
    assert body["landscape"]["nodes"]
    assert body["landscape"]["links"]


def test_post_research_rejects_an_invalid_result_limit() -> None:
    client = TestClient(app)

    response = client.post("/api/research", json={"topic": "RAG", "max_results": 0})

    assert response.status_code == 422


def test_post_research_returns_a_controlled_error_when_the_pipeline_fails(monkeypatch) -> None:
    def fake_run(*, topic: str, max_results: int) -> ResearchResponse:
        raise RuntimeError("fixture failure")

    monkeypatch.setattr("app.main.pipeline.run", fake_run)
    client = TestClient(app)

    response = client.post("/api/research", json={"topic": "RAG", "max_results": 3})

    assert response.status_code == 500
    assert response.json()["detail"] == "Research pipeline failed. Please try again later."
