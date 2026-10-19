import wave
from pathlib import Path

import httpx
import pytest

from clarivo.core.config import Settings
from clarivo.integrations.media.openrouter_transcriber import (
    AudioChunk,
    OpenRouterTranscriber,
)
from clarivo.workers.lecture_processing import build_worker


def build_transcriber(**overrides) -> OpenRouterTranscriber:
    values = {
        "api_key": "test-key",
        "model": "openai/whisper-large-v3",
        "chunk_seconds": 300,
        "overlap_seconds": 2,
        "request_timeout_seconds": 90,
        "media_cpu_threads": 2,
    }
    values.update(overrides)
    return OpenRouterTranscriber(**values)


def test_worker_requires_openrouter_api_key() -> None:
    settings = Settings(_env_file=None, openrouter_api_key=None)

    with pytest.raises(RuntimeError, match="CLARIVO_OPENROUTER_API_KEY"):
        build_worker(settings)


def test_worker_rejects_blank_openrouter_api_key() -> None:
    settings = Settings(_env_file=None, openrouter_api_key="  ")

    with pytest.raises(RuntimeError, match="CLARIVO_OPENROUTER_API_KEY"):
        build_worker(settings)


def test_openrouter_segments_preserve_global_timestamps(tmp_path: Path) -> None:
    chunk = AudioChunk(
        path=tmp_path / "chunk.wav",
        start_seconds=300.0,
        end_seconds=600.0,
    )
    segments = build_transcriber()._segments_from_payload(
        {
            "language": "en",
            "segments": [
                {"start": 0.0, "end": 4.5, "text": "First segment"},
                {"start": 4.5, "end": 9.0, "text": "Second segment"},
            ],
        },
        chunk=chunk,
        first_index=5,
        accepted_until=300.0,
    )

    assert [
        (segment.index, segment.start_seconds, segment.end_seconds)
        for segment in segments
    ] == [(5, 300.0, 304.5), (6, 304.5, 309.0)]


def test_openrouter_segments_drop_fully_overlapped_content(tmp_path: Path) -> None:
    chunk = AudioChunk(
        path=tmp_path / "chunk.wav",
        start_seconds=298.0,
        end_seconds=598.0,
    )
    segments = build_transcriber()._segments_from_payload(
        {
            "segments": [
                {"start": 0.0, "end": 1.0, "text": "Duplicate"},
                {"start": 1.5, "end": 5.0, "text": "Boundary sentence"},
            ]
        },
        chunk=chunk,
        first_index=4,
        accepted_until=300.0,
    )

    assert len(segments) == 1
    assert segments[0].index == 4
    assert segments[0].start_seconds == 299.5
    assert segments[0].end_seconds == 303.0


def test_audio_extraction_uses_bounded_overlapping_chunks(tmp_path: Path) -> None:
    source = tmp_path / "source.wav"
    sample_rate = 16_000
    with wave.open(str(source), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(b"\0\0" * sample_rate * 5)

    transcriber = build_transcriber(chunk_seconds=2, overlap_seconds=1)
    chunks = list(transcriber._extract_audio_chunks(source, tmp_path))

    assert [(chunk.start_seconds, chunk.end_seconds) for chunk in chunks] == [
        (0.0, 2.0),
        (1.0, 3.0),
        (2.0, 4.0),
        (3.0, 5.0),
    ]
    assert all(chunk.path.stat().st_size < 70_000 for chunk in chunks)


def test_transcription_request_is_multipart(tmp_path: Path) -> None:
    chunk_path = tmp_path / "chunk.wav"
    chunk_path.write_bytes(b"RIFFtest")

    def handle_request(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert request.url == OpenRouterTranscriber.endpoint
        assert b'openai/whisper-large-v3' in body
        assert b'name="timestamp_granularities[]"' in body
        assert b'name="file"; filename="chunk.wav"' in body
        return httpx.Response(200, json={"text": "A transcript"})

    with httpx.Client(transport=httpx.MockTransport(handle_request)) as client:
        payload = build_transcriber()._transcribe_chunk(client, chunk_path)

    assert payload == {"text": "A transcript"}
