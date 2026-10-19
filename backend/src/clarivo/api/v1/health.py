from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["Api is healthy"] = "Api is healthy"


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API liveness",
    description="Returns successfully when the FastAPI process can accept requests.",
)
async def health() -> HealthResponse:
    return HealthResponse()

