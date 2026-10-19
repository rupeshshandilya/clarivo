# Clarivo frontend

Responsive Next.js frontend for the AI Learning Companion.

## Run locally

```bash
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. The FastAPI backend defaults to
`http://localhost:8000/api/v1`.

The production script uses Next.js's supported Webpack compiler because some
restricted macOS environments prevent Turbopack's CSS worker from opening its
internal local port.

Until authentication is implemented, the server uses the optional
`CLARIVO_DEFAULT_STUDENT_ID` and `CLARIVO_DEFAULT_TEACHER_ID` values. If they
are empty, it uses the first profile returned by each API.

Integrated flows include student lecture discovery, range-based video playback, playback progress and
timestamped doubts, plus teacher analytics, lecture listing, video upload, and
processing queue submission.

## Structure

```text
src/
├── app/                    # Routes, layouts, metadata, and global CSS
│   ├── (student)/          # Student route group
│   └── (teacher)/          # Teacher route group
├── components/             # Reusable layout and UI primitives
├── features/               # Business features, grouped by domain
│   ├── lectures/           # Video learning and lecture API contracts
│   └── tutoring/           # AI tutoring presentation
└── lib/                    # Framework-independent config and HTTP helpers
```

Pages remain server components by default. Browser-only media and interaction
code is kept in small client components.
