# Repository Guidelines

## Project Structure & Module Organization

This repository contains a FastAPI backend and a Next.js frontend.

- `Backend/app/main.py` defines the API and `/api` routes.
- `Backend/app/services/research_pipeline.py` contains research and analysis logic.
- `Backend/app/schemas.py` defines Pydantic request/response models; `config.py` loads settings from `.env`.
- `Frontend/src/app/` contains App Router pages, layout, and global CSS.
- `Frontend/src/components/` holds reusable React UI components.
- `Frontend/public/` is for static assets. Keep generated files such as `__pycache__/` and `.next/` out of commits.

## Build, Test, and Development Commands

Run commands from the relevant application directory.

- `cd Frontend; npm install` installs frontend dependencies.
- `cd Frontend; npm run dev` starts Next.js development mode.
- `cd Frontend; npm run lint` runs ESLint and Next.js TypeScript rules.
- `cd Frontend; npm run build` creates a production build.
- `cd Backend; pip install -r requirements.txt` installs Python dependencies.
- `cd Backend; uvicorn app.main:app --reload --port 8000` runs the API locally. Check `GET /api/health` afterward.

## Coding Style & Naming Conventions

Use TypeScript with strict typing; place page-level code in `src/app` and name components in PascalCase (for example, `ResearchDashboard`). Use the `@/` alias for frontend imports. Follow the existing two-space TypeScript indentation and run `npm run lint` before submitting.

Use Python type hints and four-space indentation. Keep API models in `schemas.py`, settings in `config.py`, and domain logic in `services/`. Use `snake_case` for Python functions, modules, and variables; use clear Pydantic model names such as `ResearchResponse`.

## Testing Guidelines

No automated test suite is currently configured. Add focused tests with each behavior change: FastAPI endpoint tests under `Backend/tests/` and component tests under `Frontend/src/**/*.test.tsx` when test tooling is introduced. At minimum, lint and build the frontend and manually verify `/api/health` and affected research requests.

## Commit & Pull Request Guidelines

The existing history uses short, imperative messages such as `feat/Initial Structure`. Continue with concise, scoped messages, e.g. `feat: add paper filtering` or `fix: validate result limits`. Keep commits narrowly focused. Pull requests should explain the change, note API or configuration impacts, link related issues when available, and include screenshots for visible frontend changes.

## Security & Configuration

Store local secrets only in untracked `.env` files. Do not commit API keys, research data with restricted access, or environment-specific values. Review CORS and validation changes carefully because backend endpoints are exposed to the frontend.
