import time
import wave
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import httpx

from clarivo.modules.lectures.application.processing import (
    ProgressReporter,
    TranscriptSegment,
)


@dataclass(frozen=True, slots=True)
class AudioChunk:
    path: Path
    start_seconds: float
    end_seconds: float


class OpenRouterTranscriber:
    endpoint = "https://openrouter.ai/api/v1/audio/transcriptions"
    sample_rate = 16_000
    sample_width = 2
    max_attempts = 3

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        chunk_seconds: int,
        overlap_seconds: int,
        request_timeout_seconds: float,
        media_cpu_threads: int,
    ) -> None:
        if not api_key.strip():
            raise ValueError("OpenRouter API key is required")
        if overlap_seconds >= chunk_seconds:
            raise ValueError("Audio chunk overlap must be shorter than the chunk")
        self.api_key = api_key
        self.model = model
        self.chunk_seconds = chunk_seconds
        self.overlap_seconds = overlap_seconds
        self.request_timeout_seconds = request_timeout_seconds
        self.media_cpu_threads = media_cpu_threads

    def transcribe(
        self,
        video_path: Path,
        duration_seconds: int,
        report_progress: ProgressReporter,
    ) -> tuple[TranscriptSegment, ...]:
        """Transcribe bounded audio chunks and return ordered, de-duplicated segments."""
        transcript: list[TranscriptSegment] = []
        next_index = 0
        accepted_until = 0.0
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "Clarivo/0.1",
        }
        timeout = httpx.Timeout(self.request_timeout_seconds)

        with (
            TemporaryDirectory(prefix="clarivo-audio-") as temporary_directory,
            httpx.Client(headers=headers, timeout=timeout) as client,
        ):
            chunks = self._extract_audio_chunks(video_path, Path(temporary_directory))
            for chunk in chunks:
                payload = self._transcribe_chunk(client, chunk.path)
                segments = self._segments_from_payload(
                    payload,
                    chunk=chunk,
                    first_index=next_index,
                    accepted_until=accepted_until,
                )
                transcript.extend(segments)
                next_index += len(segments)
                if segments:
                    accepted_until = max(accepted_until, segments[-1].end_seconds)
                chunk.path.unlink(missing_ok=True)
                progress = min(
                    90,
                    5
                    + int(
                        (min(chunk.end_seconds, duration_seconds) / duration_seconds)
                        * 85
                    ),
                )
                report_progress(progress)

        if not transcript:
            raise RuntimeError("OpenRouter transcription produced no text")
        return tuple(transcript)

    def _transcribe_chunk(self, client: httpx.Client, chunk_path: Path) -> dict[str, Any]:
        """Return one provider JSON response, retrying only transient request failures."""
        for attempt in range(self.max_attempts):
            try:
                with chunk_path.open("rb") as audio_file:
                    response = client.post(
                        self.endpoint,
                        data={
                            "model": self.model,
                            "response_format": "verbose_json",
                            "timestamp_granularities[]": "segment",
                        },
                        files={"file": (chunk_path.name, audio_file, "audio/wav")},
                    )
            except httpx.HTTPError as error:
                if attempt + 1 == self.max_attempts:
                    raise RuntimeError("OpenRouter transcription request failed") from error
                time.sleep(2**attempt)
                continue

            if response.status_code < 400:
                try:
                    payload = response.json()
                except ValueError as error:
                    raise RuntimeError("OpenRouter returned invalid JSON") from error
                if not isinstance(payload, dict):
                    raise RuntimeError("OpenRouter returned an invalid transcription response")
                return payload

            if response.status_code != 429 and response.status_code < 500:
                raise RuntimeError(
                    f"OpenRouter transcription failed with status {response.status_code}: "
                    f"{response.text[:500]}"
                )
            if attempt + 1 == self.max_attempts:
                raise RuntimeError(
                    f"OpenRouter transcription failed with status {response.status_code}"
                )
            time.sleep(self._retry_delay(response, attempt))

        raise RuntimeError("OpenRouter transcription request failed")

    @staticmethod
    def _retry_delay(response: httpx.Response, attempt: int) -> float:
        try:
            return min(30.0, max(1.0, float(response.headers.get("Retry-After", ""))))
        except ValueError:
            return float(2**attempt)

    @staticmethod
    def _segments_from_payload(
        payload: dict[str, Any],
        *,
        chunk: AudioChunk,
        first_index: int,
        accepted_until: float,
    ) -> tuple[TranscriptSegment, ...]:
        """Normalize one chunk response and return segments outside prior overlap."""
        language = payload.get("language")
        language = language if isinstance(language, str) else None
        raw_segments = payload.get("segments")
        if not isinstance(raw_segments, list):
            text = payload.get("text")
            if not isinstance(text, str) or not text.strip():
                return ()
            raw_segments = [
                {
                    "start": 0.0,
                    "end": chunk.end_seconds - chunk.start_seconds,
                    "text": text,
                }
            ]

        segments: list[TranscriptSegment] = []
        for raw_segment in raw_segments:
            if not isinstance(raw_segment, dict):
                continue
            text = raw_segment.get("text")
            if not isinstance(text, str) or not text.strip():
                continue
            try:
                start_seconds = chunk.start_seconds + max(0.0, float(raw_segment["start"]))
                end_seconds = chunk.start_seconds + max(0.0, float(raw_segment["end"]))
            except (KeyError, TypeError, ValueError):
                continue
            if end_seconds <= accepted_until or end_seconds <= start_seconds:
                continue
            segments.append(
                TranscriptSegment(
                    index=first_index + len(segments),
                    start_seconds=start_seconds,
                    end_seconds=min(end_seconds, chunk.end_seconds),
                    text=text.strip(),
                    language=language,
                )
            )
        return tuple(segments)

    def _extract_audio_chunks(
        self, video_path: Path, temporary_directory: Path
    ) -> Iterator[AudioChunk]:
        """Yield overlapping mono WAV chunks while keeping memory bounded to one chunk."""
        try:
            import av
        except ImportError as error:
            raise RuntimeError(
                "Worker dependencies are missing; install the backend with the 'worker' extra"
            ) from error

        chunk_samples = self.chunk_seconds * self.sample_rate
        overlap_samples = self.overlap_seconds * self.sample_rate
        stride_samples = chunk_samples - overlap_samples
        chunk_bytes = chunk_samples * self.sample_width
        stride_bytes = stride_samples * self.sample_width
        overlap_bytes = overlap_samples * self.sample_width
        pending = bytearray()
        chunk_index = 0
        chunk_start_sample = 0
        emitted_chunk = False

        with av.open(str(video_path)) as container:
            if not container.streams.audio:
                raise RuntimeError("The uploaded file has no audio stream")
            stream = container.streams.audio[0]
            stream.codec_context.thread_count = self.media_cpu_threads
            resampler = av.AudioResampler(
                format="s16",
                layout="mono",
                rate=self.sample_rate,
            )

            def converted_frames() -> Iterator[Any]:
                for frame in container.decode(stream):
                    yield from resampler.resample(frame)
                flushed_frames = resampler.resample(None)
                if flushed_frames:
                    yield from flushed_frames

            for frame in converted_frames():
                pending.extend(frame.to_ndarray().tobytes())
                while len(pending) >= chunk_bytes:
                    payload = bytes(pending[:chunk_bytes])
                    yield self._write_chunk(
                        temporary_directory,
                        chunk_index,
                        chunk_start_sample,
                        payload,
                    )
                    emitted_chunk = True
                    chunk_index += 1
                    chunk_start_sample += stride_samples
                    del pending[:stride_bytes]

        if pending and (not emitted_chunk or len(pending) > overlap_bytes):
            yield self._write_chunk(
                temporary_directory,
                chunk_index,
                chunk_start_sample,
                bytes(pending),
            )

    def _write_chunk(
        self,
        temporary_directory: Path,
        chunk_index: int,
        start_sample: int,
        pcm: bytes,
    ) -> AudioChunk:
        """Persist PCM as WAV and return its absolute lecture-time boundaries."""
        path = temporary_directory / f"audio-{chunk_index:06d}.wav"
        with wave.open(str(path), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(self.sample_width)
            output.setframerate(self.sample_rate)
            output.writeframes(pcm)
        sample_count = len(pcm) / self.sample_width
        start_seconds = start_sample / self.sample_rate
        return AudioChunk(
            path=path,
            start_seconds=start_seconds,
            end_seconds=start_seconds + (sample_count / self.sample_rate),
        )
