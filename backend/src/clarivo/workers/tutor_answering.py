import argparse
import asyncio
import logging
import os
import signal
import socket
from contextlib import suppress
from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from clarivo.core.config import Settings, get_settings
from clarivo.core.logging import configure_logging
from clarivo.db import models as db_models  # noqa: F401
from clarivo.db.session import dispose_database, session_factory
from clarivo.integrations.ai.openrouter_tutor import OpenRouterTutor
from clarivo.integrations.media.frame_extractor import VideoFrameExtractor
from clarivo.modules.tutoring.infrastructure.repository import DoubtRepository

logger = logging.getLogger(__name__)


class TutorAnsweringWorker:
    def __init__(
        self,
        *,
        sessions: async_sessionmaker[AsyncSession],
        tutor: OpenRouterTutor,
        frame_extractor: VideoFrameExtractor,
        worker_id: str,
        lease_seconds: int,
        max_attempts: int,
        past_context_seconds: int,
        future_context_seconds: int,
        context_max_characters: int,
    ) -> None:
        self.sessions = sessions
        self.tutor = tutor
        self.frame_extractor = frame_extractor
        self.worker_id = worker_id
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts
        self.past_context_seconds = past_context_seconds
        self.future_context_seconds = future_context_seconds
        self.context_max_characters = context_max_characters

    async def process_one(self) -> bool:
        """Answer at most one claimable doubt and return whether a job was claimed."""
        async with self.sessions() as session:
            repository = DoubtRepository(session)
            doubt = await repository.claim_next(
                worker_id=self.worker_id,
                lease_seconds=self.lease_seconds,
                max_attempts=self.max_attempts,
            )
            if doubt is None:
                return False
            context = await repository.transcript_context(
                lecture_id=doubt.lecture_id,
                timestamp_seconds=doubt.timestamp_seconds,
                past_context_seconds=self.past_context_seconds,
                future_context_seconds=self.future_context_seconds,
                max_characters=self.context_max_characters,
            )
            video_path = await repository.lecture_video_path(doubt.lecture_id)

        logger.info("Answering doubt %s", doubt.id)
        try:
            if video_path is None:
                raise RuntimeError("Lecture video is unavailable")
            selection = None
            if (
                doubt.selection_x is not None
                and doubt.selection_y is not None
                and doubt.selection_width is not None
                and doubt.selection_height is not None
            ):
                selection = (
                    doubt.selection_x,
                    doubt.selection_y,
                    doubt.selection_width,
                    doubt.selection_height,
                )
            frame_jpeg = await self.frame_extractor.extract(
                Path(video_path), doubt.timestamp_seconds, selection
            )
            answer_parts: list[str] = []
            buffered_characters = 0
            async for chunk in self.tutor.stream_answer(
                question=doubt.question,
                transcript_context=context,
                frame_jpeg=frame_jpeg,
                language=doubt.language,
                explanation_style=doubt.explanation_style,
            ):
                answer_parts.append(chunk)
                buffered_characters += len(chunk)
                if buffered_characters < 80:
                    continue
                answer = "".join(answer_parts)
                async with self.sessions() as session:
                    saved = await DoubtRepository(session).save_partial_answer(
                        doubt.id, worker_id=self.worker_id, answer=answer
                    )
                if not saved:
                    raise RuntimeError("Worker no longer owns the tutor job")
                buffered_characters = 0

            answer = "".join(answer_parts).strip()
            if not answer:
                raise RuntimeError("OpenRouter returned an empty tutor answer")
            async with self.sessions() as session:
                completed = await DoubtRepository(session).complete(
                    doubt.id, worker_id=self.worker_id, answer=answer
                )
            if not completed:
                raise RuntimeError("Worker no longer owns the tutor job")
            logger.info("Doubt %s answered", doubt.id)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            logger.exception("Doubt %s answering failed", doubt.id)
            async with self.sessions() as session:
                await DoubtRepository(session).fail(
                    doubt.id,
                    worker_id=self.worker_id,
                    error=str(error) or error.__class__.__name__,
                )
        return True


def build_worker(settings: Settings) -> TutorAnsweringWorker:
    """Build and return a multimodal tutor worker from application settings."""
    api_key = (
        settings.openrouter_api_key.get_secret_value()
        if settings.openrouter_api_key is not None
        else ""
    )
    if not api_key.strip():
        raise RuntimeError(
            "CLARIVO_OPENROUTER_API_KEY is required before starting the tutor worker"
        )
    worker_id = f"{socket.gethostname()}-{os.getpid()}-{uuid4().hex[:8]}"
    tutor = OpenRouterTutor(
        api_key=api_key,
        model=settings.tutor_model,
        request_timeout_seconds=settings.tutor_request_timeout_seconds,
        max_tokens=settings.tutor_max_tokens,
    )
    frame_extractor = VideoFrameExtractor(
        max_width=settings.tutor_frame_max_width,
        jpeg_quality=settings.tutor_frame_jpeg_quality,
        media_cpu_threads=settings.media_cpu_threads,
    )
    return TutorAnsweringWorker(
        sessions=session_factory,
        tutor=tutor,
        frame_extractor=frame_extractor,
        worker_id=worker_id,
        lease_seconds=settings.worker_lease_seconds,
        max_attempts=settings.worker_max_attempts,
        past_context_seconds=settings.transcript_past_context_seconds,
        future_context_seconds=settings.transcript_future_context_seconds,
        context_max_characters=settings.tutor_context_max_characters,
    )


async def run(*, once: bool) -> None:
    """Run one tutor job or poll continuously until a stop signal is received."""
    settings = get_settings()
    configure_logging(settings.log_level)
    worker = build_worker(settings)
    if once:
        try:
            await worker.process_one()
        finally:
            await dispose_database()
        return

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for received_signal in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(received_signal, stop.set)

    logger.info("Tutor worker started")
    try:
        while not stop.is_set():
            processed = await worker.process_one()
            if not processed:
                with suppress(TimeoutError):
                    await asyncio.wait_for(
                        stop.wait(), timeout=settings.worker_poll_interval_seconds
                    )
    finally:
        await dispose_database()
        logger.info("Tutor worker stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Answer queued Clarivo student questions")
    parser.add_argument("--once", action="store_true", help="Process at most one question")
    arguments = parser.parse_args()
    asyncio.run(run(once=arguments.once))


if __name__ == "__main__":
    main()
