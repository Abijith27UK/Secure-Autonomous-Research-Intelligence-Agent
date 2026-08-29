from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.schemas import ResearchRequest, ResearchResponse
from app.services.research_pipeline import ResearchPipeline

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = ResearchPipeline()


@app.get(settings.api_prefix + "/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.get(settings.api_prefix + "/research", response_model=ResearchResponse)
def run_research_get(
    topic: str = Query(..., min_length=2, max_length=200),
    max_results: int = Query(8, ge=1, le=20),
) -> ResearchResponse:
    return pipeline.run(topic=topic, max_results=max_results)


@app.post(settings.api_prefix + "/research", response_model=ResearchResponse)
def run_research_post(payload: ResearchRequest) -> ResearchResponse:
    return pipeline.run(topic=payload.topic, max_results=payload.max_results)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
