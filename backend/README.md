# Clarivo backend

Minimal FastAPI foundation for the Clarivo modular monolith.

## Local setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
uvicorn clarivo.main:app --reload
```

The service is available at `http://localhost:8000`; its health endpoint is
`GET /api/v1/health`.

Run checks with:

```bash
ruff check .
pytest
```

Create a database migration with:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Boundaries

- `api`: HTTP transport, middleware, and versioned routing.
- `core`: process-wide settings and logging.
- `db`: shared SQLAlchemy engine, sessions, and model metadata.
- `modules`: business capabilities; each module owns its domain and persistence logic.
- `integrations`: adapters for AI, transcription, embeddings, media, and storage.
- `workers`: background jobs and multi-step lecture-processing pipelines.

Feature code should depend inward: API and infrastructure may use application/domain code,
but domain code must not depend on FastAPI, SQLAlchemy, or external providers.

Current product-scope decisions are recorded in [`docs/product-decisions.md`](docs/product-decisions.md).
The teacher endpoint inventory is documented in [`docs/teacher-api.md`](docs/teacher-api.md).

