# Student API

All endpoints are versioned under `/api/v1`. Authentication is intentionally absent, so the
student scope is represented by the `{student_id}` path parameter.

## Profiles and preferences

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/students` | Create a student learning profile. |
| `GET` | `/students` | List profiles with cursor pagination. |
| `GET` | `/students/{student_id}` | Get a profile and learning preferences. |
| `PATCH` | `/students/{student_id}` | Update profile, language, or explanation style. |
| `DELETE` | `/students/{student_id}` | Delete a student and dependent learning records. |

Languages are `english`, `hindi`, and `hinglish`. Explanation styles are `simple`, `example`,
`step_by_step`, `analogy`, and `visual`.

## Published lectures

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/students/{student_id}/lectures` | Discover published recorded lectures. |
| `GET` | `/students/{student_id}/lectures/{lecture_id}` | Get one published lecture. |
| `GET` | `/students/{student_id}/lectures/{lecture_id}/video` | Stream a published recording with byte-range support. |

Draft, processing, failed, and ready lectures are never returned through student endpoints.
The video endpoint also enforces published status and supports HTTP range requests used by players
for seeking and resume playback.

## Playback progress

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/students/{student_id}/progress` | List recent lecture progress. |
| `GET` | `/students/{student_id}/progress/{lecture_id}` | Read progress for one lecture. |
| `PUT` | `/students/{student_id}/progress/{lecture_id}` | Idempotently create or update progress. |
| `DELETE` | `/students/{student_id}/progress/{lecture_id}` | Reset progress. |

Progress records contain the resume position, cumulative watched seconds, completion state, and
last watched timestamp.

## Doubts and revision

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/students/{student_id}/doubts` | Ask and automatically save a contextual doubt. |
| `GET` | `/students/{student_id}/doubts` | List saved doubt history. |
| `GET` | `/students/{student_id}/doubts/{doubt_id}` | Get one doubt. |
| `POST` | `/students/{student_id}/doubts/{doubt_id}/follow-ups` | Ask a contextual follow-up. |
| `PATCH` | `/students/{student_id}/doubts/{doubt_id}/understanding` | Mark understanding state. |
| `DELETE` | `/students/{student_id}/doubts/{doubt_id}` | Delete a saved doubt. |
| `GET` | `/students/{student_id}/revision` | List doubts marked `needs_revision`. |
| `GET` | `/students/{student_id}/lectures/{lecture_id}/suggested-questions` | Get question suggestions. |

Doubts are persisted immediately with `queued` status. The `clarivo-tutor-worker` transitions them
through `processing` to `answered` or `failed`. Each answer receives the exact video frame at the
saved timestamp plus transcript segments from the configured two-minute lookback and three-minute
lookahead window. The visual input supports questions about board writing, diagrams, charts,
slides, demonstrations, and PDF pages visible in the recording. It does not ingest a separate PDF
attachment that was never shown in the lecture video.

Point-and-circle selections use normalized coordinates from `0` to `1`. All four fields—`x`, `y`,
`width`, and `height`—must be sent together, and the rectangle must remain inside the frame.

## Pagination

All collection endpoints accept `limit` (default `50`, maximum `100`) and an optional `cursor`.
Pass the final item ID from the current page as the next page's cursor. Composite indexes keep page
retrieval bounded as history grows.

## Current trust boundary

Student and teacher APIs must remain local or behind a protected internal gateway until identity,
institution membership, enrollment rules, and authorization are implemented.

