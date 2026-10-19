import argparse
import asyncio
import logging
import os
import signal
import socket
from contextlib import suppress
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from clarivo.core.config import Settings, get_settings
from clarivo.core.logging import configure_logging
from clarivo.db import models as db_models  # noqa: F401
from clarivo.db.session import dispose_database, session_factory
from clarivo.integrations.media.local_processor import LocalMediaProcessor
from clarivo.integrations.media.openrouter_transcriber import OpenRouterTranscriber
from clarivo.modules.lectures.application.processing import LectureProcessor
from clarivo.modules.lectures.infrastructure.processing_repository import (
    LectureProcessingRepository,
)

logger = logging.getLogger(__name__)


class LectureProcessingWorker:
    def __init__(
        self,
        *,
        sessions: async_sessionmaker[AsyncSession],
        processor: LectureProcessor,
        worker_id: str,
        lease_seconds: int,
        max_attempts: int,
    ) -> None:
        self.sessions = sessions
        self.processor = processor
        self.worker_id = worker_id
        self.lease_seconds = lease_seconds
        self.max_attempts = max_attempts

    async def process_one(self) -> bool:
        """Process at most one claimable lecture and return whether a job was claimed."""
        async with self.sessions() as session:
            lecture = await LectureProcessingRepository(session).claim_next(
                worker_id=self.worker_id,
                lease_seconds=self.lease_seconds,
                max_attempts=self.max_attempts,
            )
        if lecture is None:
            return False

        lecture_id = lecture.id
        video_path = Path(lecture.video_path or "")
        heartbeat_stop = asyncio.Event()
        lease_lost = asyncio.Event()
        progress_updates: asyncio.Queue[int | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def report_progress(progress: int) -> None:
            loop.call_soon_threadsafe(progress_updates.put_nowait, progress)

        heartbeat = asyncio.create_task(
            self._heartbeat(lecture_id, heartbeat_stop, lease_lost)
        )
        progress_writer = asyncio.create_task(
            self._write_progress(lecture_id, progress_updates, lease_lost)
        )
        logger.info("Processing lecture %s", lecture_id)
        try:
            result = await self.processor.process(
                str(lecture_id), video_path, report_progress
            )
            if lease_lost.is_set():
                raise RuntimeError("Worker lost its processing lease")
            async with self.sessions() as session:
                completed = await LectureProcessingRepository(session).complete(
                    lecture_id,
                    worker_id=self.worker_id,
                    result=result,
                )
            if not completed:
                raise RuntimeError("Worker no longer owns the processing job")
            logger.info("Lecture %s is ready", lecture_id)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            logger.exception("Lecture %s processing failed", lecture_id)
            async with self.sessions() as session:
                await LectureProcessingRepository(session).fail(
                    lecture_id,
                    worker_id=self.worker_id,
                    error=str(error) or error.__class__.__name__,
                )
        finally:
            heartbeat_stop.set()
            heartbeat.cancel()
            with suppress(asyncio.CancelledError):
                await heartbeat
            progress_updates.put_nowait(None)
            await progress_writer
        return True

    async def _write_progress(
        self,
        lecture_id: UUID,
        updates: asyncio.Queue[int | None],
        lease_lost: asyncio.Event,
    ) -> None:
        """Persist increasing progress updates until the producer closes the queue."""
        last_progress = 1
        while (progress := await updates.get()) is not None:
            if progress <= last_progress:
                continue
            try:
                async with self.sessions() as session:
                    updated = await LectureProcessingRepository(session).update_progress(
                        lecture_id,
                        worker_id=self.worker_id,
                        progress=progress,
                    )
            except Exception:
                logger.exception("Could not update progress for lecture %s", lecture_id)
                continue
            if not updated:
                lease_lost.set()
                return
            last_progress = progress

    async def _heartbeat(
        self, lecture_id: UUID, stop: asyncio.Event, lease_lost: asyncio.Event
    ) -> None:
        """Renew ownership periodically and signal when this worker loses the lease."""
        interval = max(10, self.lease_seconds // 3)
        while not stop.is_set():
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
                return
            except TimeoutError:
                pass
            try:
                async with self.sessions() as session:
                    renewed = await LectureProcessingRepository(session).renew_lease(
                        lecture_id,
                        worker_id=self.worker_id,
                        lease_seconds=self.lease_seconds,
                    )
            except Exception:
                logger.exception("Could not renew lease for lecture %s", lecture_id)
                lease_lost.set()
                return
            if not renewed:
                lease_lost.set()
                return


def build_worker(settings: Settings) -> LectureProcessingWorker:
    """Build and return a lecture worker from validated application settings."""
    api_key = (
        settings.openrouter_api_key.get_secret_value()
        if settings.openrouter_api_key is not None
        else ""
    )
    if not api_key.strip():
        raise RuntimeError(
            "CLARIVO_OPENROUTER_API_KEY is required before starting the lecture worker"
        )
    worker_id = f"{socket.gethostname()}-{os.getpid()}-{uuid4().hex[:8]}"
    transcriber = OpenRouterTranscriber(
        api_key=api_key,
        model=settings.transcription_model,
        chunk_seconds=settings.transcription_chunk_seconds,
        overlap_seconds=settings.transcription_chunk_overlap_seconds,
        request_timeout_seconds=settings.transcription_request_timeout_seconds,
        media_cpu_threads=settings.media_cpu_threads,
    )
    processor = LocalMediaProcessor(
        output_root=settings.processed_storage_path,
        transcriber=transcriber,
        keyframe_interval_seconds=settings.keyframe_interval_seconds,
        media_cpu_threads=settings.media_cpu_threads,
    )
    return LectureProcessingWorker(
        sessions=session_factory,
        processor=processor,
        worker_id=worker_id,
        lease_seconds=settings.worker_lease_seconds,
        max_attempts=settings.worker_max_attempts,
    )


async def run(*, once: bool) -> None:
    """Run one job or poll continuously until the process receives a stop signal."""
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

    logger.info("Lecture worker started")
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
        logger.info("Lecture worker stopped")


def main() -> None:
    parser = argparse.ArgumentParser(description="Process queued Clarivo lectures")
    parser.add_argument("--once", action="store_true", help="Process at most one lecture")
    arguments = parser.parse_args()
    asyncio.run(run(once=arguments.once))


if __name__ == "__main__":
    main()
