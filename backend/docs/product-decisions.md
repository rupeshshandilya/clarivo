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

The tutor may use transcript content from before the student's current position and at most five
minutes after it. The forward window is configured through
`CLARIVO_TRANSCRIPT_FUTURE_CONTEXT_SECONDS` and defaults to `300` seconds.

The configured window is a maximum, not a requirement to expose future content. Retrieval and
prompting must still avoid giving away later answers or concepts unnecessarily.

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
