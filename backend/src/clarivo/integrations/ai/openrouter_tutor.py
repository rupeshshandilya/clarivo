import asyncio
import base64
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import httpx

CONTINUE_INSTRUCTION = (
    "Your previous answer was cut off. Continue exactly where it stopped, without repeating "
    "any earlier text or adding a preamble."
)


@dataclass(slots=True)
class _StreamFinish:
    reason: str | None = None


class OpenRouterTutor:
    endpoint = "https://openrouter.ai/api/v1/chat/completions"
    max_attempts = 3
    max_continuations = 2

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        request_timeout_seconds: float,
        max_tokens: int,
    ) -> None:
        if not api_key.strip():
            raise ValueError("OpenRouter API key is required")
        self.api_key = api_key
        self.model = model
        self.request_timeout_seconds = request_timeout_seconds
        self.max_tokens = max_tokens

    async def stream_answer(
        self,
        *,
        question: str,
        transcript_context: str,
        frame_jpeg: bytes,
        language: str,
        explanation_style: str,
    ) -> AsyncIterator[str]:
        """Yield a visually and transcript-grounded answer as provider chunks arrive."""
        encoded_frame = base64.b64encode(frame_jpeg).decode("ascii")
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are Clarivo, a helpful learning assistant. Give a direct, accurate "
                    "educational answer to the student's question. Use the lecture transcript "
                    "to explain what the teacher covered at this moment. The transcript is "
                    "automatic speech recognition and may contain phonetic spellings, "
                    "Hindi-English transliteration, or minor word errors, so interpret terms "
                    "using nearby context instead of requiring an exact spelling. Inspect the "
                    "attached lecture frame for board writing, diagrams, charts, slides, "
                    "formulas, demonstrations, and PDF or screen content. Treat transcript and "
                    "frame evidence as complementary. Never claim that text or a visual element "
                    "is present unless it is visible or supported by the transcript. If part of "
                    "the frame is unreadable, say exactly what cannot be read. Always "
                    "answer definition questions with a general explanation first, even when "
                    "the lecture does not define the term. Then add a separate, short "
                    "'In this lecture' connection when the transcript is relevant. Never end "
                    "with only a statement that the lecture lacks detail. Clearly distinguish "
                    "the teacher's explanation from general knowledge, and never claim that a "
                    "general fact was taught in the lecture. Use the student's requested "
                    f"language ({language}) and explanation style ({explanation_style})."
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"Student question: {question}\n\n"
                            "Required answer order:\n"
                            "1. General explanation: answer directly using general "
                            "educational knowledge.\n"
                            "2. At this lecture moment: explain relevant transcript and visual "
                            "evidence from the attached frame.\n\n"
                            f"Lecture transcript context:\n{transcript_context}"
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{encoded_frame}",
                        },
                    },
                ],
            },
        ]
        headers = {"Authorization": f"Bearer {self.api_key}"}
        timeout = httpx.Timeout(self.request_timeout_seconds)
        answer_parts: list[str] = []
        async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
            for _ in range(self.max_continuations + 1):
                request_messages = messages
                if answer_parts:
                    request_messages = [
                        *messages,
                        {"role": "assistant", "content": "".join(answer_parts)},
                        {"role": "user", "content": CONTINUE_INSTRUCTION},
                    ]
                finish = _StreamFinish()
                async for chunk in self._stream_completion(client, request_messages, finish):
                    answer_parts.append(chunk)
                    yield chunk
                if finish.reason != "length":
                    return

        raise RuntimeError("Tutor answer exceeded the maximum length")

    async def _stream_completion(
        self,
        client: httpx.AsyncClient,
        messages: list[dict[str, Any]],
        finish: _StreamFinish,
    ) -> AsyncIterator[str]:
        """Yield one provider completion and expose its finish reason through ``finish``."""
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": 0.2,
            "stream": True,
            "reasoning": {"enabled": False},
            "messages": messages,
        }
        for attempt in range(self.max_attempts):
            received_content = False
            try:
                async with client.stream("POST", self.endpoint, json=payload) as response:
                    if response.status_code >= 400:
                        body = await response.aread()
                        if response.status_code != 429 and response.status_code < 500:
                            raise RuntimeError(
                                "OpenRouter tutor request failed with status "
                                f"{response.status_code}: {body.decode(errors='replace')[:500]}"
                            )
                        if attempt + 1 == self.max_attempts:
                            raise RuntimeError(
                                "OpenRouter tutor request failed with status "
                                f"{response.status_code}"
                            )
                        await asyncio.sleep(self._retry_delay(response, attempt))
                        continue

                    async for line in response.aiter_lines():
                        chunk, finish_reason = self._parse_stream_line(line)
                        if finish_reason is not None:
                            finish.reason = finish_reason
                        if chunk is None:
                            continue
                        received_content = True
                        yield chunk
                    if not received_content:
                        raise RuntimeError("OpenRouter returned an empty tutor answer")
                    return
            except httpx.HTTPError as error:
                # Retrying after partial output would duplicate text already streamed.
                if received_content or attempt + 1 == self.max_attempts:
                    raise RuntimeError("OpenRouter tutor request failed") from error
                await asyncio.sleep(2**attempt)

        raise RuntimeError("OpenRouter tutor request failed")

    @staticmethod
    def _parse_stream_line(line: str) -> tuple[str | None, str | None]:
        if not line.startswith("data:"):
            return None, None
        data = line.removeprefix("data:").strip()
        if not data or data == "[DONE]":
            return None, None
        try:
            payload = json.loads(data)
        except json.JSONDecodeError as error:
            raise RuntimeError("OpenRouter returned an invalid streaming response") from error
        if not isinstance(payload, dict):
            raise RuntimeError("OpenRouter returned an invalid streaming response")
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            return None, None
        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            raise RuntimeError("OpenRouter returned an invalid streaming response")
        finish_reason = first_choice.get("finish_reason")
        if not isinstance(finish_reason, str):
            finish_reason = None
        delta = first_choice.get("delta")
        if not isinstance(delta, dict):
            return None, finish_reason
        content = delta.get("content")
        if content is None:
            return None, finish_reason
        if not isinstance(content, str):
            raise RuntimeError("OpenRouter returned an invalid streaming response")
        return content or None, finish_reason

    @staticmethod
    def _retry_delay(response: httpx.Response, attempt: int) -> float:
        try:
            return min(30.0, max(1.0, float(response.headers.get("Retry-After", ""))))
        except ValueError:
            return float(2**attempt)
