# Secure Autonomous Research Intelligence Agent

This MVP lets a user submit a research topic, retrieve relevant arXiv records, rank them, create prototype clusters, and view a simple research landscape.

## Architecture

- `Frontend/` is a Next.js dashboard that calls the backend and renders papers, clusters, and an SVG landscape.
- `Backend/` is a FastAPI service. `app/services/research_pipeline.py` retrieves arXiv metadata and performs the current analysis pipeline.

The client sends `POST /api/research` with `topic` and `max_results`. The backend retrieves arXiv candidates, deterministically removes duplicate arXiv IDs (or normalized titles when no ID is available), ranks the remaining candidates, then performs heuristic extraction, prototype clustering, and landscape generation.

## Ranking

Retrieval and ranking are separate components. `ArxivRetriever` only returns normalized candidate records. The pipeline selects a ranker through `RESEARCH_RANKER`:

- `tfidf` is the dependency-free default. It ranks title-and-abstract text with TF-IDF cosine similarity; scores are in `[0, 1]`.
- `embedding` uses the optional local `sentence-transformers` package with `all-MiniLM-L6-v2` by default. The model is loaded once per process and produces normalized cosine scores in `[0, 1]`.

`sentence-transformers` is intentionally not a required dependency: it adds a large model/runtime download and is not needed for normal Windows setup or deterministic tests. If `embedding` is selected but its package or model is unavailable, the backend logs a clear warning and explicitly falls back to TF-IDF. No API key, GPU, or cross-encoder is used.

## Frontend setup

```powershell
cd Frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

`NEXT_PUBLIC_API_BASE_URL` defaults to `http://localhost:8000` when unset. Run `npm run lint` for static checks. `npm run build` requires access to Google Fonts because the current layout uses `next/font/google`.

## Backend setup (Windows)

Use Python 3.12. The dependencies support Python 3.12 and the previous checked-in environment was created with it.

```powershell
cd Backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` for that terminal or invoke `.venv\Scripts\python.exe` directly. `CORS_ORIGINS` is a JSON array and defaults to `http://localhost:3000`. Set `RESEARCH_RANKER=embedding` only after running `pip install sentence-transformers` and allowing the selected local model to download once.

## Tests

From `Backend/`, with the environment activated:

```powershell
pytest
python -m compileall -q app
```

Tests use local fixture records and mock the API pipeline; they do not make arXiv network requests.

## Current limitations

This is intentionally an MVP. TF-IDF is the default ranker; embedding ranking is an optional local adapter, not a cross-encoder. Extraction is heuristic and clustering is prototype-level. LLM integration, MCP, a security runtime, PostgreSQL persistence, scheduling, authentication, caching, and production deployment configuration are not implemented.
