from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.core.config import Settings, get_settings
from clarivo.db.session import get_db_session
from clarivo.modules.lectures.api.schemas import (
    CourseCreate,
    CourseResponse,
    CourseUpdate,
    LectureCreate,
    LectureResponse,
    LectureUpdate,
    ProcessingStatusResponse,
)
from clarivo.modules.lectures.application.service import LectureService
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.users.infrastructure.repository import TeacherRepository

router = APIRouter(prefix="/teachers/{teacher_id}", tags=["teacher lectures"])
Session = Annotated[AsyncSession, Depends(get_db_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def build_service(session: AsyncSession, settings: Settings) -> LectureService:
    return LectureService(LectureRepository(session), settings)


@router.post("/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_course(
    teacher_id: UUID, payload: CourseCreate, session: Session
) -> CourseResponse:
    await TeacherRepository(session).get(teacher_id)
    course = await LectureRepository(session).create_course(
        teacher_id, payload.model_dump(mode="json")
    )
    return CourseResponse.model_validate(course)


@router.get("/courses", response_model=list[CourseResponse])
async def list_courses(teacher_id: UUID, session: Session) -> list[CourseResponse]:
    await TeacherRepository(session).get(teacher_id)
    courses = await LectureRepository(session).list_courses(teacher_id)
    return [CourseResponse.model_validate(course) for course in courses]


@router.get("/courses/{course_id}", response_model=CourseResponse)
async def get_course(teacher_id: UUID, course_id: UUID, session: Session) -> CourseResponse:
    course = await LectureRepository(session).get_course(teacher_id, course_id)
    return CourseResponse.model_validate(course)


@router.patch("/courses/{course_id}", response_model=CourseResponse)
async def update_course(
    teacher_id: UUID, course_id: UUID, payload: CourseUpdate, session: Session
) -> CourseResponse:
    course = await LectureRepository(session).update_course(
        teacher_id, course_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return CourseResponse.model_validate(course)


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    teacher_id: UUID, course_id: UUID, session: Session, settings: AppSettings
) -> Response:
    await build_service(session, settings).delete_course(teacher_id, course_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/lectures", response_model=LectureResponse, status_code=status.HTTP_201_CREATED)
async def create_lecture(
    teacher_id: UUID, payload: LectureCreate, session: Session
) -> LectureResponse:
    repository = LectureRepository(session)
    await repository.get_course(teacher_id, payload.course_id)
    values = payload.model_dump(exclude={"course_id"}, mode="json")
    lecture = await repository.create_lecture(teacher_id, payload.course_id, values)
    return LectureResponse.model_validate(lecture)


@router.get("/lectures", response_model=list[LectureResponse])
async def list_lectures(
    teacher_id: UUID,
    session: Session,
    course_id: Annotated[UUID | None, Query()] = None,
) -> list[LectureResponse]:
    await TeacherRepository(session).get(teacher_id)
    lectures = await LectureRepository(session).list_lectures(teacher_id, course_id)
    return [LectureResponse.model_validate(lecture) for lecture in lectures]


@router.get("/lectures/{lecture_id}", response_model=LectureResponse)
async def get_lecture(teacher_id: UUID, lecture_id: UUID, session: Session) -> LectureResponse:
    lecture = await LectureRepository(session).get_lecture(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.patch("/lectures/{lecture_id}", response_model=LectureResponse)
async def update_lecture(
    teacher_id: UUID, lecture_id: UUID, payload: LectureUpdate, session: Session
) -> LectureResponse:
    lecture = await LectureRepository(session).update_lecture(
        teacher_id, lecture_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return LectureResponse.model_validate(lecture)


@router.delete("/lectures/{lecture_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> Response:
    await build_service(session, settings).delete_lecture(teacher_id, lecture_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/lectures/{lecture_id}/video", response_model=LectureResponse)
async def upload_lecture_video(
    teacher_id: UUID,
    lecture_id: UUID,
    session: Session,
    settings: AppSettings,
    video: Annotated[UploadFile, File(description="Recorded lecture video")],
) -> LectureResponse:
    lecture = await build_service(session, settings).upload_video(teacher_id, lecture_id, video)
    return LectureResponse.model_validate(lecture)


@router.post("/lectures/{lecture_id}/process", response_model=LectureResponse)
async def queue_lecture_processing(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).queue_processing(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.post("/lectures/{lecture_id}/reprocess", response_model=LectureResponse)
async def reprocess_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).queue_processing(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.get("/lectures/{lecture_id}/processing-status", response_model=ProcessingStatusResponse)
async def get_processing_status(
    teacher_id: UUID, lecture_id: UUID, session: Session
) -> ProcessingStatusResponse:
    lecture = await LectureRepository(session).get_lecture(teacher_id, lecture_id)
    return ProcessingStatusResponse(
        lecture_id=lecture.id,
        status=lecture.status,
        progress=lecture.processing_progress,
        error=lecture.processing_error,
    )


@router.post("/lectures/{lecture_id}/publish", response_model=LectureResponse)
async def publish_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).publish(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.post("/lectures/{lecture_id}/unpublish", response_model=LectureResponse)
async def unpublish_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).unpublish(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)

