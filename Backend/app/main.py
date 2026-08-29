import logging

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.schemas import ResearchRequest, ResearchResponse
from app.services.research_pipeline import ResearchPipeline

app = FastAPI(title=settings.app_name, version="0.1.0")
logger = logging.getLogger(__name__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = ResearchPipeline()


def run_pipeline(topic: str, max_results: int) -> ResearchResponse:
    try:
        return pipeline.run(topic=topic, max_results=max_results)
    except Exception:
        logger.exception(
            "Research pipeline failed (topic_length=%s, max_results=%s)",
            len(topic),
            max_results,
        )
        raise HTTPException(status_code=500, detail="Research pipeline failed. Please try again later.") from None


@app.get(settings.api_prefix + "/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.get(settings.api_prefix + "/research", response_model=ResearchResponse)
def run_research_get(
    topic: str = Query(..., min_length=2, max_length=200),
    max_results: int = Query(8, ge=1, le=20),
) -> ResearchResponse:
    return run_pipeline(topic=topic, max_results=max_results)


@app.post(settings.api_prefix + "/research", response_model=ResearchResponse)
def run_research_post(payload: ResearchRequest) -> ResearchResponse:
    return run_pipeline(topic=payload.topic, max_results=payload.max_results)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
