import asyncio
import json
import os
import tempfile
import time
from typing import TypeVar

from fastapi import status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.schemas import (
    AudioRecommendationResponse,
    ImageIdentificationResponse,
    TextRecommendationResponse,
    VideoSkillsResponse,
)
from common.errors import AppError

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class MultimodalAIClient:
    """Wrapper around Google Gemini GenAI SDK with strict Pydantic JSON validation."""

    def __init__(self) -> None:
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        if not settings.gemini_api_key:
            raise AppError(
                code="AI_KEY_MISSING",
                message="GEMINI_API_KEY is not configured in environment.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        if self._client is None:
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    def _model_candidates(self) -> list[str]:
        seen: set[str] = set()
        candidates: list[str] = []
        for model in [settings.gemini_model, *settings.fallback_models_list]:
            if model and model not in seen:
                seen.add(model)
                candidates.append(model)
        return candidates

    def _map_api_error(self, exc: Exception) -> AppError:
        msg = str(exc)
        status_code = getattr(exc, "code", None)
        if status_code in (401, 403) or "API_KEY_INVALID" in msg or "PERMISSION_DENIED" in msg:
            return AppError(
                code="AI_AUTH_ERROR",
                message="Google AI API key was rejected or lacks permission for this model.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"provider_error": msg[:300]},
            )
        if status_code == 429 or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
            return AppError(
                code="AI_RATE_LIMITED",
                message="Google AI API rate limit or quota exceeded. Please retry shortly.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                details={"provider_error": msg[:300]},
            )
        if status_code == 400:
            return AppError(
                code="AI_BAD_REQUEST",
                message="The uploaded input could not be processed by the AI model.",
                status_code=status.HTTP_400_BAD_REQUEST,
                details={"provider_error": msg[:300]},
            )
        return AppError(
            code="AI_PROVIDER_ERROR",
            message="Upstream AI provider failed to generate a response.",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"provider_error": msg[:300]},
        )

    def _parse_and_validate(self, raw_text: str | None, schema: type[SchemaT]) -> SchemaT:
        if not raw_text:
            raise AppError(
                code="EMPTY_AI_RESPONSE",
                message="AI model returned an empty response.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise AppError(
                code="INVALID_AI_JSON",
                message="AI model returned non-JSON content.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"preview": cleaned[:200]},
            ) from exc

        try:
            return schema.model_validate(data)
        except ValidationError as exc:
            raise AppError(
                code="AI_SCHEMA_MISMATCH",
                message="AI model output did not match the required Pydantic schema.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"errors": exc.errors()},
            ) from exc

    def _strip_additional_properties(self, node: object) -> object:
        """Gemini's response_schema rejects 'additionalProperties' emitted by extra='forbid'."""
        if isinstance(node, dict):
            return {
                k: self._strip_additional_properties(v)
                for k, v in node.items()
                if k != "additionalProperties"
            }
        if isinstance(node, list):
            return [self._strip_additional_properties(item) for item in node]
        return node

    def _build_gemini_schema(self, schema: type[SchemaT]) -> dict:
        raw_schema = schema.model_json_schema()
        return self._strip_additional_properties(raw_schema)  # type: ignore[return-value]

    def _generate_structured_sync(
        self,
        contents: list,
        schema: type[SchemaT],
        system_instruction: str,
    ) -> SchemaT:
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=self._build_gemini_schema(schema),
            temperature=0.2,
        )

        last_error: Exception | None = None
        for model in self._model_candidates():
            for attempt in range(settings.max_retries + 1):
                try:
                    response = client.models.generate_content(
                        model=model,
                        contents=contents,
                        config=config,
                    )
                    return self._parse_and_validate(response.text, schema)
                except genai_errors.APIError as exc:
                    last_error = exc
                    code = getattr(exc, "code", None)
                    # Try next fallback model if current model is missing/unavailable.
                    if code == 404:
                        break
                    # Retry transient 429/503 errors with short backoff.
                    if code in (429, 500, 503) and attempt < settings.max_retries:
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    raise self._map_api_error(exc) from exc
                except AppError:
                    raise
                except Exception as exc:
                    last_error = exc
                    if attempt < settings.max_retries:
                        time.sleep(1.0 * (attempt + 1))
                        continue
                    raise self._map_api_error(exc) from exc

        raise self._map_api_error(last_error or RuntimeError("All configured Gemini models failed."))

    async def analyze_text(self, query: str) -> TextRecommendationResponse:
        system_instruction = (
            "You are a Smart Library Reading Guide assistant. "
            "Given a topic or book name, return 3 to 5 accurate, well-known book recommendations, "
            "a concise summary of the topic or book (2-3 sentences), and a reading level "
            "(one of: beginner, intermediate, advanced, general). "
            "Respond ONLY with valid JSON matching the exact schema."
        )
        prompt = f"Library request (topic or book name): {query}"
        return await asyncio.to_thread(
            self._generate_structured_sync,
            [prompt],
            TextRecommendationResponse,
            system_instruction,
        )

    async def analyze_audio(self, audio_bytes: bytes, mime_type: str) -> AudioRecommendationResponse:
        system_instruction = (
            "You are a Smart Library Voice Assistant. "
            "Transcribe the spoken audio accurately, identify the core topic or book interest, "
            "and recommend 3 to 5 suitable books. "
            "If the audio is silent or unclear, explain that in transcript, set topic to 'unclear', "
            "and provide general study-skills book recommendations. "
            "Respond ONLY with valid JSON matching the exact schema."
        )
        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
        prompt = "Listen to this spoken library request, transcribe it, extract the topic, and recommend books."
        return await asyncio.to_thread(
            self._generate_structured_sync,
            [prompt, audio_part],
            AudioRecommendationResponse,
            system_instruction,
        )

    async def analyze_image(self, image_bytes: bytes, mime_type: str) -> ImageIdentificationResponse:
        system_instruction = (
            "You are a Smart Library Cataloguer. "
            "Inspect the provided book cover photo or library catalogue card image. "
            "Extract the book title, author(s) (use 'Unknown' if not visible), and give a practical "
            "shelf_hint (e.g., Dewey Decimal class range and subject section such as "
            "'005.133 - Computer Science / Programming'). "
            "Respond ONLY with valid JSON matching the exact schema."
        )
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        prompt = "Identify the book title, author, and suggested library shelf hint from this image."
        return await asyncio.to_thread(
            self._generate_structured_sync,
            [prompt, image_part],
            ImageIdentificationResponse,
            system_instruction,
        )

    def _process_video_sync(self, video_bytes: bytes, mime_type: str, filename: str) -> VideoSkillsResponse:
        client = self._get_client()
        suffix = os.path.splitext(filename)[1] or ".mp4"
        temp_path = ""
        uploaded_file = None

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(video_bytes)
                temp_path = tmp.name

            # Use Files API for reliable video handling (works for larger clips too).
            uploaded_file = client.files.upload(
                file=temp_path,
                config=types.UploadFileConfig(mime_type=mime_type),
            )

            deadline = time.time() + settings.request_timeout_seconds
            while uploaded_file.state and uploaded_file.state.name == "PROCESSING":
                if time.time() > deadline:
                    raise AppError(
                        code="VIDEO_PROCESSING_TIMEOUT",
                        message="Timed out waiting for video processing.",
                        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    )
                time.sleep(2)
                uploaded_file = client.files.get(name=uploaded_file.name)

            if uploaded_file.state and uploaded_file.state.name == "FAILED":
                raise AppError(
                    code="VIDEO_PROCESSING_FAILED",
                    message="AI provider failed to process the uploaded video.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )

            system_instruction = (
                "You are a Smart Library Skills Tutor. "
                "Watch the library-skills video and produce a clear summary (3-5 sentences) "
                "plus 3 to 5 multiple-choice questions (each with exactly 4 options, exact answer text, "
                "and a brief explanation). "
                "Respond ONLY with valid JSON matching the exact schema."
            )
            prompt = "Summarize this library-skills video and generate multiple-choice quiz questions."
            return self._generate_structured_sync(
                [uploaded_file, prompt],
                VideoSkillsResponse,
                system_instruction,
            )
        except AppError:
            raise
        except genai_errors.APIError as exc:
            raise self._map_api_error(exc) from exc
        except Exception as exc:
            raise self._map_api_error(exc) from exc
        finally:
            if uploaded_file is not None:
                try:
                    client.files.delete(name=uploaded_file.name)
                except Exception:
                    pass
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    async def analyze_video(
        self, video_bytes: bytes, mime_type: str, filename: str
    ) -> VideoSkillsResponse:
        return await asyncio.to_thread(self._process_video_sync, video_bytes, mime_type, filename)


ai_client = MultimodalAIClient()
