# Clarivo backend

Minimal FastAPI foundation for the Clarivo modular monolith.

## Local setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,worker]'
cp .env.example .env
uvicorn clarivo.main:app --reload
```

Run the durable lecture processor in a separate terminal:

```bash
clarivo-worker
```

Use `clarivo-worker --once` to process at most one queued lecture. Workers claim jobs through
PostgreSQL row locks, renew a processing lease while transcription runs, and safely recover jobs
after a crashed worker's lease expires. Multiple worker processes can run concurrently.

The worker uses PyAV/FFmpeg libraries for bounded media decoding and keyframes. It extracts mono
audio into overlapping five-minute WAV chunks and sends them to OpenRouter's transcription API with
the open-source Whisper `large-v3` model. OpenRouter performs AI inference, so the Clarivo host does
not need a GPU. `CLARIVO_MEDIA_CPU_THREADS` bounds local media decoding, and the worker refuses to
claim a job when `CLARIVO_OPENROUTER_API_KEY` is missing. Generated frames are written below
`CLARIVO_PROCESSED_STORAGE_PATH`; timestamped transcripts and frame metadata are persisted in
PostgreSQL. A lecture reaches `ready` only after all chunks and visual context are stored.

Run the tutor worker separately to answer saved student questions:

```bash
clarivo-tutor-worker
```

For each question, it seeks to the student's exact playback timestamp, extracts one bounded JPEG
frame, and sends that frame with the configured two-minute transcript lookback and three-minute
lookahead to OpenRouter. This lets the tutor use visible board writing, diagrams, charts, slides,
and PDF or screen content without loading the full recording into memory. It stores an `answered`
or `failed` result, requires `CLARIVO_OPENROUTER_API_KEY`, and uses `CLARIVO_TUTOR_MODEL` (default:
`deepseek/deepseek-v4.1-flash`). Answers stream to connected students as the worker receives them.

The service is available at `http://localhost:8000`; its health endpoint is
`GET /api/v1/health`.

Interactive Swagger documentation is available at `http://localhost:8000/docs`, and the generated
OpenAPI 3 schema is available at `http://localhost:8000/openapi.json`. Both are disabled when
`CLARIVO_ENVIRONMENT=production`.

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
The student endpoint inventory is documented in [`docs/student-api.md`](docs/student-api.md).

