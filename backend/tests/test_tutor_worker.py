import json
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clarivo.db.base import Base
from clarivo.integrations.ai import openrouter_tutor
from clarivo.integrations.ai.openrouter_tutor import OpenRouterTutor
from clarivo.modules.lectures.infrastructure.models import (
    CourseModel,
    LectureModel,
    TranscriptSegmentModel,
)
from clarivo.modules.tutoring.infrastructure.models import DoubtModel
from clarivo.modules.users.infrastructure.models import StudentModel, TeacherModel
from clarivo.workers.tutor_answering import TutorAnsweringWorker


def test_openrouter_tutor_parses_stream_chunk_and_finish_reason() -> None:
    assert OpenRouterTutor._parse_stream_line(
        'data: {"choices":[{"delta":{"content":"Grounded "},"finish_reason":null}]}'
    ) == ("Grounded ", None)
    assert OpenRouterTutor._parse_stream_line(
        'data: {"choices":[{"delta":{"content":""},"finish_reason":"length"}]}'
    ) == (None, "length")
    assert OpenRouterTutor._parse_stream_line("data: [DONE]") == (None, None)


def sse_body(content: str, finish_reason: str) -> bytes:
    events = (
        {"choices": [{"delta": {"content": content}, "finish_reason": None}]},
        {"choices": [{"delta": {}, "finish_reason": finish_reason}]},
    )
    lines = [f"data: {json.dumps(event)}" for event in events]
    return ("\n\n".join([*lines, "data: [DONE]"]) + "\n\n").encode()


@pytest.mark.asyncio
async def test_openrouter_tutor_continues_answer_cut_off_by_token_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = iter(
        (sse_body("Helium is a noble ", "length"), sse_body("gas.", "stop"))
    )
    requests: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return httpx.Response(200, content=next(responses))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        openrouter_tutor.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    tutor = OpenRouterTutor(
        api_key="test-key", model="test-model", request_timeout_seconds=10, max_tokens=64
    )

    chunks = [
        chunk
        async for chunk in tutor.stream_answer(
            question="What is helium?",
            transcript_context="",
            frame_jpeg=b"jpeg-frame",
            language="hinglish",
            explanation_style="simple",
        )
    ]

    assert "".join(chunks) == "Helium is a noble gas."
    assert len(requests) == 2
    image_url = requests[0]["messages"][1]["content"][1]["image_url"]["url"]
    assert image_url.startswith("data:image/jpeg;base64,")
    assert requests[1]["messages"][-2] == {
        "role": "assistant",
        "content": "Helium is a noble ",
    }
    assert requests[1]["messages"][-1]["role"] == "user"


class RecordingTutor:
    def __init__(self) -> None:
        self.context = ""

    async def stream_answer(
        self,
        *,
        question: str,
        transcript_context: str,
        frame_jpeg: bytes,
        language: str,
        explanation_style: str,
    ) -> AsyncIterator[str]:
        assert question == "What does inertia mean?"
        assert language == "hinglish"
        assert explanation_style == "step_by_step"
        assert frame_jpeg == b"current-frame"
        self.context = transcript_context
        yield "Inertia is an object's resistance "
        yield "to a change in motion."


class RecordingFrameExtractor:
    async def extract(
        self,
        video_path: Path,
        timestamp_seconds: int,
        selection: tuple[float, float, float, float] | None = None,
    ) -> bytes:
        assert video_path == Path("/tmp/test-lecture.mp4")
        assert timestamp_seconds == 200
        assert selection is None
        return b"current-frame"


async def seed_doubt(sessions) -> UUID:
    async with sessions() as session:
        teacher = TeacherModel(
            display_name="Anita Sharma",
            institution_name="North Star School",
            institution_type="school",
        )
        student = StudentModel(
            display_name="Aarav Mehta",
            preferred_language="hinglish",
            explanation_style="step_by_step",
        )
        session.add_all((teacher, student))
        await session.flush()
        course = CourseModel(
            teacher_id=teacher.id,
            title="Grade 10 Physics",
            subject="Physics",
        )
        session.add(course)
        await session.flush()
        lecture = LectureModel(
            teacher_id=teacher.id,
            course_id=course.id,
            title="Newton's Laws",
            status="published",
            video_path="/tmp/test-lecture.mp4",
        )
        session.add(lecture)
        await session.flush()
        session.add_all(
            (
                TranscriptSegmentModel(
                    lecture_id=lecture.id,
                    segment_index=0,
                    start_seconds=0,
                    end_seconds=60,
                    text="This earlier text must not be included.",
                ),
                TranscriptSegmentModel(
                    lecture_id=lecture.id,
                    segment_index=1,
                    start_seconds=100,
                    end_seconds=210,
                    text="This overlapping text must be included.",
                ),
                TranscriptSegmentModel(
                    lecture_id=lecture.id,
                    segment_index=2,
                    start_seconds=200,
                    end_seconds=210,
                    text="Inertia resists changes in an object's motion.",
                ),
                TranscriptSegmentModel(
                    lecture_id=lecture.id,
                    segment_index=3,
                    start_seconds=381,
                    end_seconds=391,
                    text="This later text is outside the five-minute window.",
                ),
            )
        )
        doubt = DoubtModel(
            student_id=student.id,
            lecture_id=lecture.id,
            timestamp_seconds=200,
            question="What does inertia mean?",
            language="hinglish",
            explanation_style="step_by_step",
        )
        session.add(doubt)
        await session.commit()
        return doubt.id


@pytest.mark.asyncio
async def test_tutor_worker_answers_with_bounded_transcript_context() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    doubt_id = await seed_doubt(sessions)
    tutor = RecordingTutor()
    worker = TutorAnsweringWorker(
        sessions=sessions,
        tutor=tutor,  # type: ignore[arg-type]
        frame_extractor=RecordingFrameExtractor(),  # type: ignore[arg-type]
        worker_id="test-worker",
        lease_seconds=60,
        max_attempts=3,
        past_context_seconds=120,
        future_context_seconds=180,
        context_max_characters=12_000,
    )

    assert await worker.process_one() is True
    assert await worker.process_one() is False

    async with sessions() as session:
        doubt = await session.scalar(select(DoubtModel).where(DoubtModel.id == doubt_id))

    assert doubt is not None
    assert doubt.status == "answered"
    assert doubt.answer == "Inertia is an object's resistance to a change in motion."
    assert doubt.answer_error is None
    assert doubt.answer_worker_id is None
    assert "resists changes" in tutor.context
    assert "overlapping text" in tutor.context
    assert "earlier text" not in tutor.context
    assert "later text" not in tutor.context
    await engine.dispose()
