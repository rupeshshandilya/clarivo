from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clarivo.core.config import Settings, get_settings
from clarivo.db.base import Base
from clarivo.db.session import get_db_session
from clarivo.main import create_app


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

        course_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/courses",
            json={"title": "Grade 10 Physics", "subject": "Physics", "level": "Grade 10"},
        )
        assert course_response.status_code == 201
        course_id = course_response.json()["id"]

        lecture_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/lectures",
            json={"course_id": course_id, "title": "Newton's Laws"},
        )
        assert lecture_response.status_code == 201
        lecture_id = lecture_response.json()["id"]

        upload_response = await client.put(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/video",
            files={"video": ("lecture.mp4", b"recorded-video", "video/mp4")},
        )
        assert upload_response.status_code == 200
        assert upload_response.json()["status"] == "uploaded"

        process_response = await client.post(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/process"
        )
        assert process_response.status_code == 200
        assert process_response.json()["status"] == "queued"

        status_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/processing-status"
        )
        assert status_response.json() == {
            "lecture_id": lecture_id,
            "status": "queued",
            "progress": 0,
            "error": None,
        }

        overview_response = await client.get(
            f"/api/v1/teachers/{teacher_id}/analytics/overview"
        )
        assert overview_response.status_code == 200
        assert overview_response.json()["courses"] == 1
        assert overview_response.json()["lectures"] == 1
        assert overview_response.json()["processing_lectures"] == 1

    await engine.dispose()

