from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clarivo.db.base import Base
from clarivo.db.session import get_db_session
from clarivo.main import create_app
from clarivo.modules.lectures.infrastructure.models import CourseModel, LectureModel
from clarivo.modules.tutoring.infrastructure.models import DoubtModel
from clarivo.modules.users.infrastructure.models import TeacherModel


@pytest.mark.asyncio
async def test_student_learning_workflow(tmp_path) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sessions() as session:
        teacher = TeacherModel(
            display_name="Anita Sharma",
            institution_name="North Star School",
            institution_type="school",
        )
        session.add(teacher)
        await session.flush()
        course = CourseModel(
            teacher_id=teacher.id,
            title="Grade 10 Physics",
            subject="Physics",
        )
        session.add(course)
        await session.flush()
        video_path = tmp_path / "newtons-laws.mp4"
        video_path.write_bytes(b"recorded-video-content")
        lecture = LectureModel(
            teacher_id=teacher.id,
            course_id=course.id,
            title="Newton's Laws",
            status="published",
            video_path=str(video_path),
            original_filename="newtons-laws.mp4",
            video_content_type="video/mp4",
            video_size_bytes=video_path.stat().st_size,
        )
        session.add(lecture)
        await session.commit()
        lecture_id = str(lecture.id)

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db_session] = override_session
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        student_response = await client.post(
            "/api/v1/students",
            json={
                "display_name": "Aarav Mehta",
                "preferred_language": "hinglish",
                "explanation_style": "step_by_step",
            },
        )
        assert student_response.status_code == 201
        student_id = student_response.json()["id"]

        lectures_response = await client.get(
            f"/api/v1/students/{student_id}/lectures"
        )
        assert lectures_response.status_code == 200
        assert [item["id"] for item in lectures_response.json()] == [lecture_id]

        video_response = await client.get(
            f"/api/v1/students/{student_id}/lectures/{lecture_id}/video"
        )
        assert video_response.status_code == 200
        assert video_response.content == b"recorded-video-content"
        assert video_response.headers["accept-ranges"] == "bytes"
        assert video_response.headers["content-type"] == "video/mp4"

        range_response = await client.get(
            f"/api/v1/students/{student_id}/lectures/{lecture_id}/video",
            headers={"Range": "bytes=0-7"},
        )
        assert range_response.status_code == 206
        assert range_response.content == b"recorded"
        assert range_response.headers["content-range"] == "bytes 0-7/22"

        progress_response = await client.put(
            f"/api/v1/students/{student_id}/progress/{lecture_id}",
            json={"position_seconds": 125, "watched_seconds": 120, "completed": False},
        )
        assert progress_response.status_code == 200
        assert progress_response.json()["position_seconds"] == 125

        doubt_ids: list[str] = []
        for question in (
            "Why does inertia depend on mass?",
            "Can you give a real-life example?",
            "Show the intermediate calculation.",
        ):
            doubt_response = await client.post(
                f"/api/v1/students/{student_id}/doubts",
                json={
                    "lecture_id": lecture_id,
                    "timestamp_seconds": 125,
                    "question": question,
                },
            )
            assert doubt_response.status_code == 202
            assert doubt_response.json()["status"] == "queued"
            assert doubt_response.json()["language"] == "hinglish"
            assert doubt_response.json()["answer"] is None
            doubt_ids.append(doubt_response.json()["id"])

        first_page = await client.get(
            f"/api/v1/students/{student_id}/doubts", params={"limit": 2}
        )
        assert len(first_page.json()) == 2
        second_page = await client.get(
            f"/api/v1/students/{student_id}/doubts",
            params={"limit": 2, "cursor": first_page.json()[-1]["id"]},
        )
        assert len(second_page.json()) == 1

        follow_up = await client.post(
            f"/api/v1/students/{student_id}/doubts/{doubt_ids[0]}/follow-ups",
            json={"question": "Can you explain that more simply?"},
        )
        assert follow_up.status_code == 202
        assert follow_up.json()["parent_doubt_id"] == doubt_ids[0]

        revision_update = await client.patch(
            f"/api/v1/students/{student_id}/doubts/{doubt_ids[0]}/understanding",
            json={"understanding_status": "needs_revision"},
        )
        assert revision_update.status_code == 200

        revision_response = await client.get(
            f"/api/v1/students/{student_id}/revision"
        )
        assert [item["id"] for item in revision_response.json()] == [doubt_ids[0]]

        async with sessions() as session:
            answered_doubt = await session.get(DoubtModel, UUID(doubt_ids[0]))
            assert answered_doubt is not None
            answered_doubt.status = "answered"
            answered_doubt.answer = "Mass increases inertia."
            await session.commit()

        stream_response = await client.get(
            f"/api/v1/students/{student_id}/doubts/{doubt_ids[0]}/stream"
        )
        assert stream_response.status_code == 200
        assert '"status":"answered"' in stream_response.text
        assert '"answer":"Mass increases inertia."' in stream_response.text

    await engine.dispose()

