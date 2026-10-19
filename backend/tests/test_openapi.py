import pytest
from httpx import ASGITransport, AsyncClient

from clarivo.main import create_app


@pytest.mark.asyncio
async def test_swagger_and_openapi_document_platform_apis() -> None:
    app = create_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        docs_response = await client.get("/docs")
        schema_response = await client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert "Swagger UI" in docs_response.text

    schema = schema_response.json()
    assert schema["info"]["title"] == "Clarivo API"
    assert {tag["name"] for tag in schema["tags"]} == {
        "health",
        "teachers",
        "teacher lectures",
        "teacher analytics",
        "students",
        "student lectures",
        "student progress",
        "student tutoring",
    }
    assert schema["paths"]["/api/v1/teachers"]["post"]["summary"] == (
        "Create a teacher profile"
    )
    teacher_video_path = schema["paths"][
        "/api/v1/teachers/{teacher_id}/lectures/{lecture_id}/video"
    ]
    assert {"get", "put", "delete"} <= teacher_video_path.keys()
    assert "/api/v1/students/{student_id}/doubts" in schema["paths"]
    assert (
        "/api/v1/students/{student_id}/lectures/{lecture_id}/video"
        in schema["paths"]
    )
    assert "securitySchemes" not in schema.get("components", {})

