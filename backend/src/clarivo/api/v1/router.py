from fastapi import APIRouter

from clarivo.api.v1.health import router as health_router
from clarivo.modules.lectures.api.router import router as teacher_lectures_router
from clarivo.modules.teacher_analytics.api.router import router as teacher_analytics_router
from clarivo.modules.users.api.router import router as teachers_router

router = APIRouter()
router.include_router(health_router)
router.include_router(teachers_router)
router.include_router(teacher_lectures_router)
router.include_router(teacher_analytics_router)

