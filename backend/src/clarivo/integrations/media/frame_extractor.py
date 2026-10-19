from io import BytesIO
from pathlib import Path
from typing import Any

from anyio import to_thread


class VideoFrameExtractor:
    def __init__(self, *, max_width: int, jpeg_quality: int, media_cpu_threads: int) -> None:
        self.max_width = max_width
        self.jpeg_quality = jpeg_quality
        self.media_cpu_threads = media_cpu_threads

    async def extract(
        self,
        video_path: Path,
        timestamp_seconds: int,
        selection: tuple[float, float, float, float] | None = None,
    ) -> bytes:
        """Return a bounded JPEG for the timestamp, optionally cropped to a normalized box."""
        return await to_thread.run_sync(
            self._extract_sync, video_path, timestamp_seconds, selection
        )

    def _extract_sync(
        self,
        video_path: Path,
        timestamp_seconds: int,
        selection: tuple[float, float, float, float] | None,
    ) -> bytes:
        """Seek and decode one frame synchronously without loading the full recording."""
        try:
            import av
        except ImportError as error:
            raise RuntimeError(
                "Worker dependencies are missing; install the backend with the 'worker' extra"
            ) from error

        if not video_path.is_file():
            raise FileNotFoundError(f"Lecture video not found: {video_path}")

        with av.open(str(video_path)) as container:
            if not container.streams.video:
                raise RuntimeError("The uploaded file has no video stream")
            stream = container.streams.video[0]
            stream.codec_context.thread_count = self.media_cpu_threads
            target = max(0, timestamp_seconds)
            container.seek(int(target * av.time_base), backward=True, any_frame=False)
            frame = self._nearest_frame(container, stream, target)
            if frame is None:
                raise RuntimeError("Could not decode the requested lecture frame")
            image = frame.to_image()

        if selection is not None:
            image = self._crop(image, selection)
        if image.width > self.max_width:
            next_height = max(1, round(image.height * self.max_width / image.width))
            image.thumbnail((self.max_width, next_height))

        output = BytesIO()
        image.convert("RGB").save(output, format="JPEG", quality=self.jpeg_quality, optimize=True)
        return output.getvalue()

    @staticmethod
    def _nearest_frame(container: Any, stream: Any, target_seconds: int) -> Any | None:
        """Return the decoded frame nearest the target within the seeked GOP."""
        nearest = None
        nearest_distance = float("inf")
        for frame in container.decode(stream):
            frame_seconds = float(frame.time or 0)
            distance = abs(frame_seconds - target_seconds)
            if distance < nearest_distance:
                nearest = frame
                nearest_distance = distance
            if frame_seconds >= target_seconds:
                break
        return nearest

    @staticmethod
    def _crop(image: Any, selection: tuple[float, float, float, float]) -> Any:
        """Return the image region described by normalized x, y, width, and height."""
        x, y, width, height = selection
        left = round(x * image.width)
        top = round(y * image.height)
        right = round((x + width) * image.width)
        bottom = round((y + height) * image.height)
        return image.crop((left, top, right, bottom))
