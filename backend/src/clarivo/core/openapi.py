API_DESCRIPTION = """
Clarivo's teacher API manages teacher profiles, subject-agnostic courses, recorded lectures,
processing workflows, publication, and aggregated learning analytics.

## Current scope

- Recorded lectures only
- Local video storage during development
- No authentication or authorization yet
- Analytics contracts are stable, but interaction-based analytics remain empty until student
  learning events are implemented

## Ownership

Teacher-owned resources are scoped by the `teacher_id` path parameter. A course or lecture from
another teacher returns `404` rather than leaking cross-teacher resource information.

## Lecture lifecycle

`draft` -> `uploaded` -> `queued` -> `processing` -> `ready` -> `published`

A failed processing attempt uses the `failed` state and may be queued again through the reprocess
endpoint.

## Errors

- `404` - the teacher-owned resource does not exist
- `409` - the requested upload or lifecycle transition is invalid
- `422` - request validation failed

These APIs must remain in a protected development environment until authentication and
institutional authorization are implemented.
"""

OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Service liveness checks.",
    },
    {
        "name": "teachers",
        "description": "Teacher and institution profile management. No login is created.",
    },
    {
        "name": "teacher lectures",
        "description": (
            "Teacher-owned courses, recorded lecture uploads, processing state, and publication."
        ),
    },
    {
        "name": "teacher analytics",
        "description": (
            "Aggregated lecture and learning insights. Interaction-based results are empty until "
            "student learning-event persistence is implemented."
        ),
    },
    {
        "name": "students",
        "description": "Student profiles and explicit learning preferences. No login is created.",
    },
    {
        "name": "student lectures",
        "description": "Cursor-paginated discovery of published recorded lectures.",
    },
    {
        "name": "student progress",
        "description": "Idempotent playback position, watch time, and completion tracking.",
    },
    {
        "name": "student tutoring",
        "description": (
            "Automatically saved contextual doubts, follow-ups, understanding state, and revision."
        ),
    },
]

