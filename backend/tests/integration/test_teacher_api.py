from collections.abc import AsyncIterator
from pathlib import Path
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clarivo.core.config import Settings, get_settings
from clarivo.db.base import Base
from clarivo.db.session import get_db_session
from clarivo.main import create_app
from clarivo.modules.lectures.infrastructure.models import LectureModel, TranscriptSegmentModel


@pytest.mark.asyncio
async def test_teacher_recorded_lecture_workflow(tmp_path: Path) -> None:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
    )
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    settings = Settings(
        _env_file=None,
        environment="test",
        video_storage_path=tmp_path / "videos",
        processed_storage_path=tmp_path / "processed",
        max_video_upload_bytes=1024,
    )
    app = create_app()
    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        teacher_response = await client.post(
            "/api/v1/teachers",
            json={
                "display_name": "Anita Sharma",
                "email": "anita@example.com",
                "institution_name": "North Star School",
                "institution_type": "school",
            },
        )
        assert teacher_response.status_code == 201
        teacher_id = teacher_response.json()["id"]

        duplicate_response = await client.post(
            "/api/v1/teachers",
            json={
                "display_name": "Another Teacher",
                "email": "anita@example.com",
                "institution_name": "North Star School",
                "institution_type": "school",
            },
        )
        assert duplicate_response.status_code == 409

        course_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/courses",
            json={"title": "Grade 10 Physics", "subject": "Physics", "level": "Grade 10"},
        )
        assert course_response.status_code == 201
        course_id = course_response.json()["id"]

        for title in ("Chemistry", "Mathematics"):
            response = await client.post(
                f"/api/v1/teachers/{teacher_id}/courses",
                json={"title": title, "subject": title},
            )
            assert response.status_code == 201

        first_page = await client.get(
            f"/api/v1/teachers/{teacher_id}/courses", params={"limit": 2}
        )
        assert len(first_page.json()) == 2
        second_page = await client.get(
            f"/api/v1/teachers/{teacher_id}/courses",
            params={"limit": 2, "cursor": first_page.json()[-1]["id"]},
        )
        assert len(second_page.json()) == 1
        assert {item["id"] for item in first_page.json()}.isdisjoint(
            {item["id"] for item in second_page.json()}
        )

        lecture_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/lectures",
            json={"course_id": course_id, "title": "Newton's Laws"},
        )
        assert lecture_response.status_code == 201
        lecture_id = lecture_response.json()["id"]
        lecture_uuid = UUID(lecture_id)

        upload_response = await client.put(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/video",
            files={"video": ("lecture.mp4", b"recorded-video", "video/mp4")},
        )
        assert upload_response.status_code == 200
        assert upload_response.json()["status"] == "uploaded"

        preview_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/video",
            headers={"Range": "bytes=0-7"},
        )
        assert preview_response.status_code == 206
        assert preview_response.content == b"recorded"
        assert preview_response.headers["content-range"] == "bytes 0-7/14"

        process_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/process"
        )
        assert process_response.status_code == 200
        assert process_response.json()["status"] == "queued"

        video_url = f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/video"
        queued_delete_response = await client.delete(video_url)
        assert queued_delete_response.status_code == 409

        status_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/processing-status"
        )
        status_payload = status_response.json()
        assert status_payload.pop("started_at") is None
        assert status_payload.pop("estimated_remaining_seconds") is None
        assert status_payload == {
            "lecture_id": lecture_id,
            "status": "queued",
            "progress": 0,
            "error": None,
        }

        async with sessions() as session:
            segment = TranscriptSegmentModel(
                lecture_id=lecture_uuid,
                segment_index=0,
                start_seconds=60,
                end_seconds=65,
                text="The original transcript.",
            )
            session.add(segment)
            await session.commit()
            segment_id = str(segment.id)

        transcript_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/transcript"
        )
        assert transcript_response.status_code == 200
        assert transcript_response.json()["segments"][0]["text"] == "The original transcript."

        corrected_response = await client.patch(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/transcript/{segment_id}",
            json={"text": "The corrected transcript."},
        )
        assert corrected_response.status_code == 200
        assert corrected_response.json()["text"] == "The corrected transcript."

        overview_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/analytics/overview"
        )
        assert overview_response.status_code == 200
        assert overview_response.json()["courses"] == 3
        assert overview_response.json()["lectures"] == 1
        assert overview_response.json()["processing_lectures"] == 1

        async with sessions() as session:
            lecture = await session.get(LectureModel, lecture_uuid)
            assert lecture is not None
            stored_video = Path(lecture.video_path or "")
            lecture.status = "processing"
            await session.commit()
        busy_response = await client.delete(video_url)
        assert busy_response.status_code == 409
        assert stored_video.is_file()

        async with sessions() as session:
            lecture = await session.get(LectureModel, lecture_uuid)
            assert lecture is not None
            lecture.status = "ready"
            await session.commit()
        publish_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/publish"
        )
        assert publish_response.json()["status"] == "published"
        frame_directory = tmp_path / "processed" / lecture_id / "frames"
        frame_directory.mkdir(parents=True)
        (frame_directory / "000000.jpg").write_bytes(b"frame")

        delete_video_response = await client.delete(video_url)
        assert delete_video_response.status_code == 200
        deleted_payload = delete_video_response.json()
        assert deleted_payload["status"] == "draft"
        assert deleted_payload["video_size_bytes"] is None
        assert deleted_payload["published_at"] is None
        assert not stored_video.exists()
        assert not (tmp_path / "processed" / lecture_id).exists()
        transcript_after_delete = await client.get(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/transcript"
        )
        assert transcript_after_delete.json()["segments"] == []
        assert (await client.get(video_url)).status_code == 404
        assert (await client.delete(video_url)).status_code == 404

    await engine.dispose()

