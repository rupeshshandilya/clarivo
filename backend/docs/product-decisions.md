# Product decisions

These decisions define the initial scope of the Clarivo learning companion.

## Target customers

Clarivo supports:

- Schools
- Coaching centers
- Educational institutes
- Universities

The domain model must support organizations and courses without assuming a specific type of
institution.

## Lecture model

- Teachers upload lectures.
- The initial product supports recorded lectures.
- Live lecture support is outside the initial scope.

## AI context boundary

The tutor uses a five-minute asymmetric context window: two minutes before the student's current
position and three minutes after it. The boundaries are configured through
`CLARIVO_TRANSCRIPT_PAST_CONTEXT_SECONDS` (default `120`) and
`CLARIVO_TRANSCRIPT_FUTURE_CONTEXT_SECONDS` (default `180`).

The configured window is a maximum, not a requirement to expose future content. Retrieval and
prompting must still avoid giving away later answers or concepts unnecessarily.

The tutor also extracts the exact frame at the saved playback timestamp. The frame and transcript
are complementary evidence: the frame supplies visible board, diagram, slide, PDF, and screen
content, while the transcript supplies the teacher's spoken explanation. Only one resized JPEG is
sent per question to keep local memory, network payload, and vision-token cost bounded.

## Doubt history

Questions and answers are saved automatically with their lecture ID and timestamp. This behavior
is controlled through `CLARIVO_AUTO_SAVE_DOUBTS` and defaults to enabled.

When frame selection is used, the saved doubt should also reference the frame timestamp and crop
coordinates. Retention, deletion, and student privacy controls must be defined before production.

## Subject coverage

The platform is subject-agnostic and does not enforce a fixed list of supported subjects.
AI quality must still be evaluated by subject because mathematics, science, languages, humanities,
and professional courses require different validation methods.

## Architectural implications

- Organization, course, class, lecture, and teacher ownership will be required in the data model.
- Lecture processing must produce timestamped transcripts and visual context.
- Retrieval must enforce the configured future-context boundary.
- Doubt persistence must be part of the successful answer workflow.
- Subject metadata should be extensible rather than represented by a hard-coded enumeration.
- Teacher upload and institutional data isolation will eventually require identity and authorization,
  even though authentication is not part of the current backend foundation.
