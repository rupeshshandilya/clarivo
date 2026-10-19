import math
from pathlib import Path
from typing import Any

from anyio import to_thread

from clarivo.modules.lectures.application.processing import (
    LectureFrame,
    LectureTranscriber,
    ProcessedLecture,
    ProgressReporter,
)


class LocalMediaProcessor:
    def __init__(
        self,
        *,
        output_root: Path,
        transcriber: LectureTranscriber,
        keyframe_interval_seconds: int,
        media_cpu_threads: int,
    ) -> None:
        self.output_root = output_root.resolve()
        self.transcriber = transcriber
        self.keyframe_interval_seconds = keyframe_interval_seconds
        self.media_cpu_threads = media_cpu_threads

    async def process(
        self,
        lecture_id: str,
        video_path: Path,
        report_progress: ProgressReporter,
    ) -> ProcessedLecture:
        """Process one recording off the event loop and return its transcript and frames."""
        return await to_thread.run_sync(
            self._process_sync, lecture_id, video_path, report_progress
        )

    def _process_sync(
        self,
        lecture_id: str,
        video_path: Path,
        report_progress: ProgressReporter,
    ) -> ProcessedLecture:
        """Decode media synchronously and return all persisted lecture-processing metadata."""
        try:
            import av
        except ImportError as error:
            raise RuntimeError(
                "Worker dependencies are missing; install the backend with the 'worker' extra"
            ) from error

        if not video_path.is_file():
            raise FileNotFoundError(f"Lecture video not found: {video_path}")

        with av.open(str(video_path)) as container:
            if not container.streams.video:
                raise RuntimeError("The uploaded file has no video stream")
            duration_seconds = self._duration_seconds(container)
        report_progress(5)

        transcript_segments = self.transcriber.transcribe(
            video_path,
            duration_seconds,
            report_progress,
        )
        report_progress(90)

        frames = self._extract_keyframes(
            av,
            lecture_id,
            video_path,
            duration_seconds,
            report_progress,
        )
        if not frames:
            raise RuntimeError("Keyframe extraction produced no frames")

        return ProcessedLecture(
            duration_seconds=duration_seconds,
            transcript_segments=tuple(transcript_segments),
            frames=frames,
        )

    @staticmethod
    def _duration_seconds(container: Any) -> int:
        """Return the recording duration rounded up to a positive whole second."""
        if container.duration is not None:
            import av

            return max(1, math.ceil(container.duration / av.time_base))

        stream = container.streams.video[0]
        if stream.duration is None or stream.time_base is None:
            raise RuntimeError("Video duration is unavailable")
        return max(1, math.ceil(float(stream.duration * stream.time_base)))

    def _extract_keyframes(
        self,
        av_module: Any,
        lecture_id: str,
        video_path: Path,
        duration_seconds: int,
        report_progress: ProgressReporter,
    ) -> tuple[LectureFrame, ...]:
        """Write interval-based JPEG frames and return their timestamped metadata."""
        frame_directory = self.output_root / lecture_id / "frames"
        frame_directory.mkdir(parents=True, exist_ok=True)
        for existing_frame in frame_directory.glob("*.jpg"):
            existing_frame.unlink()

        targets = range(0, duration_seconds, self.keyframe_interval_seconds)
        frames: list[LectureFrame] = []
        with av_module.open(str(video_path)) as container:
            stream = container.streams.video[0]
            stream.codec_context.thread_count = self.media_cpu_threads
            for index, target_seconds in enumerate(targets):
                container.seek(
                    int(target_seconds * av_module.time_base),
                    backward=True,
                    any_frame=False,
                )
                selected_frame = next(container.decode(stream), None)
                if selected_frame is not None:
                    actual_seconds = float(selected_frame.time or target_seconds)
                    frame_path = (frame_directory / f"{index:06d}.jpg").resolve()
                    selected_frame.to_image().save(frame_path, format="JPEG", quality=85)
                    frames.append(
                        LectureFrame(
                            index=len(frames),
                            timestamp_seconds=actual_seconds,
                            image_path=str(frame_path),
                        )
                    )
                frame_progress = 90 + math.floor(((index + 1) / len(targets)) * 9)
                report_progress(frame_progress)
        return tuple(frames)
