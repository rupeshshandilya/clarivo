# Teacher API

All endpoints are versioned under `/api/v1`. Authentication is intentionally not implemented yet,
so teacher ownership is expressed through the `{teacher_id}` path parameter.

## Teacher profiles

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/teachers` | Create a teacher profile for development and integration. |
| `GET` | `/teachers` | List teacher profiles with bounded cursor pagination. |
| `GET` | `/teachers/{teacher_id}` | Get one teacher profile. |
| `PATCH` | `/teachers/{teacher_id}` | Update teacher or institution details. |
| `DELETE` | `/teachers/{teacher_id}` | Delete a teacher profile. |

Supported institution types are `school`, `coaching_center`, `institute`, and `university`.

## Courses

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/teachers/{teacher_id}/courses` | Create a subject-agnostic course. |
| `GET` | `/teachers/{teacher_id}/courses` | List the teacher's courses. |
| `GET` | `/teachers/{teacher_id}/courses/{course_id}` | Get a course. |
| `PATCH` | `/teachers/{teacher_id}/courses/{course_id}` | Update a course. |
| `DELETE` | `/teachers/{teacher_id}/courses/{course_id}` | Delete an empty course. |

A course cannot be deleted while it contains lectures.

Teacher, course, and lecture list endpoints accept `limit` (default `50`, maximum `100`) and an
optional `cursor`. To request the next page, pass the ID of the final item from the current page as
the next request's cursor. Cursor pagination keeps deep pages efficient as data grows.

## Recorded lectures

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/teachers/{teacher_id}/lectures` | Create lecture metadata in draft state. |
| `GET` | `/teachers/{teacher_id}/lectures` | List lectures, optionally filtered by course. |
| `GET` | `/teachers/{teacher_id}/lectures/{lecture_id}` | Get lecture metadata and state. |
| `PATCH` | `/teachers/{teacher_id}/lectures/{lecture_id}` | Update title or description. |
| `DELETE` | `/teachers/{teacher_id}/lectures/{lecture_id}` | Delete metadata and its local video. |
| `PUT` | `/teachers/{teacher_id}/lectures/{lecture_id}/video` | Stream a recorded video upload. |
| `POST` | `/teachers/{teacher_id}/lectures/{lecture_id}/process` | Queue initial processing. |
| `GET` | `/teachers/{teacher_id}/lectures/{lecture_id}/video` | Preview an owned recording with byte-range support. |
| `DELETE` | `/teachers/{teacher_id}/lectures/{lecture_id}/video` | Remove the recording and its processed output; the lecture returns to draft. |
| `POST` | `/teachers/{teacher_id}/lectures/{lecture_id}/reprocess` | Queue processing again after completion or failure. |
| `GET` | `/teachers/{teacher_id}/lectures/{lecture_id}/processing-status` | Read progress and failure details. |
| `POST` | `/teachers/{teacher_id}/lectures/{lecture_id}/publish` | Publish a ready lecture. |
| `POST` | `/teachers/{teacher_id}/lectures/{lecture_id}/unpublish` | Return a published lecture to ready state. |

Lecture states are `draft`, `uploaded`, `queued`, `processing`, `ready`, `failed`, and `published`.
The separate `clarivo-worker` process claims queued lectures using PostgreSQL row locks and renewable
leases, then stores timestamped transcript segments and keyframes before moving a lecture to `ready`.
Transcription requires `CLARIVO_OPENROUTER_API_KEY`; long recordings are sent to OpenRouter as
bounded, overlapping audio chunks instead of one large upload.
While a job is active, `processing-status` reports percent completion and an approximate remaining
time. Transcription progress follows processed media timestamps, keyframe extraction occupies the
final processing stage, and completed jobs report `100` percent.

Uploads accept MP4, QuickTime, WebM, and Matroska content types. Files are streamed in 1 MiB chunks,
and the upload limit is controlled by `CLARIVO_MAX_VIDEO_UPLOAD_BYTES`.

Deleting a lecture video removes the stored file, transcript segments, and keyframes, clears
publication, and resets the lecture to `draft`. Students lose access immediately. The request is
rejected with `409` while the lecture is queued or processing so it cannot race an active worker.

## Analytics

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/teachers/{teacher_id}/analytics/overview` | Course, lecture, publication, and processing totals. |
| `GET` | `/teachers/{teacher_id}/analytics/confusion-hotspots` | High-confusion lecture moments. |
| `GET` | `/teachers/{teacher_id}/analytics/frequent-questions` | Clustered common questions. |
| `GET` | `/teachers/{teacher_id}/analytics/difficult-concepts` | Concepts with high misunderstanding. |
| `GET` | `/teachers/{teacher_id}/analytics/failed-explanations` | Moments needing alternative explanations. |
| `GET` | `/teachers/{teacher_id}/analytics/foundation-gaps` | Missing prerequisite concepts. |
| `GET` | `/teachers/{teacher_id}/analytics/recommendations` | Suggested lecture improvements. |
| `GET` | `/teachers/{teacher_id}/analytics/student-progress` | Aggregated learning progress. |

Analytics endpoints accept course and/or lecture filters where relevant and validate that the scope
belongs to the teacher. Only the overview has source data at this stage. The remaining endpoints
return stable empty contracts until student interaction and learning-event persistence is added.

## Current trust boundary

These APIs must not be exposed publicly before authentication and institutional authorization are
implemented. Until then, they are suitable only for local development or a protected internal
environment.
