from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

ProgressReporter = Callable[[int], None]


@dataclass(frozen=True, slots=True)
class TranscriptSegment:
    index: int
    start_seconds: float
    end_seconds: float
    text: str
    language: str | None


@dataclass(frozen=True, slots=True)
class LectureFrame:
    index: int
    timestamp_seconds: float
    image_path: str


@dataclass(frozen=True, slots=True)
class ProcessedLecture:
    duration_seconds: int
    transcript_segments: tuple[TranscriptSegment, ...]
    frames: tuple[LectureFrame, ...]


class LectureTranscriber(Protocol):
    def transcribe(
        self,
        video_path: Path,
        duration_seconds: int,
        report_progress: ProgressReporter,
    ) -> tuple[TranscriptSegment, ...]: ...


class LectureProcessor(Protocol):
    async def process(
        self,
        lecture_id: str,
        video_path: Path,
        report_progress: ProgressReporter,
    ) -> ProcessedLecture: ...
