from fastapi import APIRouter, Depends, File, UploadFile, status

from app.config import settings
from app.gemini_client import ai_client
from app.history import log_m1_request
from app.schemas import (
    AudioRecommendationResponse,
    ImageIdentificationResponse,
    TextQueryRequest,
    TextRecommendationResponse,
    VideoSkillsResponse,
)
from common.auth import Role, TokenUser, require_roles
from common.errors import AppError, ErrorResponse

router = APIRouter(prefix="/api/m1", tags=["Module 1 - Multimodal AI"])

ALLOWED_AUDIO_TYPES = {
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/ogg",
    "audio/flac",
    "audio/aac",
    "audio/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/webm",
}
ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
    "video/x-msvideo",
    "video/mpeg",
    "video/x-matroska",
}
ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}

EXT_MIME_FALLBACK = {
    ".mp3": "audio/mp3",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".aac": "audio/aac",
    ".m4a": "audio/mp4",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".avi": "video/x-msvideo",
    ".mpeg": "video/mpeg",
    ".mkv": "video/x-matroska",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}

COMMON_ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Bad request / invalid file."},
    401: {"model": ErrorResponse, "description": "Missing or invalid JWT access token."},
    403: {"model": ErrorResponse, "description": "Insufficient role permissions."},
    413: {"model": ErrorResponse, "description": "Uploaded file exceeds size limit."},
    415: {"model": ErrorResponse, "description": "Unsupported media type."},
    422: {"model": ErrorResponse, "description": "Request validation error."},
    429: {"model": ErrorResponse, "description": "AI provider rate limit exceeded."},
    502: {"model": ErrorResponse, "description": "AI provider error or schema mismatch."},
    500: {"model": ErrorResponse, "description": "Internal server error."},
}

_all_roles = require_roles(Role.STUDENT, Role.LIBRARIAN, Role.ADMIN)


async def _read_validated_upload(
    file: UploadFile,
    allowed_types: set[str],
    max_mb: int,
    label: str,
) -> tuple[bytes, str]:
    filename = file.filename or f"upload.{label}"
    content_type = (file.content_type or "").lower().strip()

    if content_type not in allowed_types:
        ext = ""
        if "." in filename:
            ext = "." + filename.rsplit(".", 1)[-1].lower()
        fallback = EXT_MIME_FALLBACK.get(ext)
        if fallback and fallback in allowed_types:
            content_type = fallback
        else:
            raise AppError(
                code="UNSUPPORTED_MEDIA_TYPE",
                message=f"Unsupported {label} file type '{content_type or 'unknown'}'.",
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                details={"allowed_types": sorted(allowed_types)},
            )

    if content_type == "image/jpg":
        content_type = "image/jpeg"
    elif content_type == "audio/x-m4a" or content_type == "audio/m4a":
        content_type = "audio/mp4"
    elif content_type == "audio/mpeg":
        content_type = "audio/mp3"

    max_bytes = max_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if not data:
        raise AppError(
            code="EMPTY_FILE",
            message=f"Uploaded {label} file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if len(data) > max_bytes:
        raise AppError(
            code="FILE_TOO_LARGE",
            message=f"Uploaded {label} file exceeds the {max_mb} MB limit.",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            details={"max_mb": max_mb},
        )
    return data, content_type


@router.post(
    "/text",
    response_model=TextRecommendationResponse,
    responses=COMMON_ERROR_RESPONSES,
    summary="Recommend books from a topic or book name",
)
async def recommend_from_text(
    payload: TextQueryRequest,
    user: TokenUser = Depends(_all_roles),
) -> TextRecommendationResponse:
    """Returns strict JSON: `{ recommendations[], summary, level }`."""
    result = await ai_client.analyze_text(payload.query)
    log_m1_request("text", user.user_id, user.email, user.role.value, {"query": payload.query}, result.model_dump())
    return result


@router.post(
    "/audio",
    response_model=AudioRecommendationResponse,
    responses=COMMON_ERROR_RESPONSES,
    summary="Transcribe a spoken request and recommend books",
)
async def recommend_from_audio(
    file: UploadFile = File(..., description="Audio file (mp3, wav, m4a, ogg, flac, aac, webm)."),
    user: TokenUser = Depends(_all_roles),
) -> AudioRecommendationResponse:
    """Returns strict JSON: `{ transcript, topic, recommendations[] }`."""
    audio_bytes, mime_type = await _read_validated_upload(
        file, ALLOWED_AUDIO_TYPES, settings.max_audio_mb, "audio"
    )
    result = await ai_client.analyze_audio(audio_bytes, mime_type)
    log_m1_request(
        "audio",
        user.user_id,
        user.email,
        user.role.value,
        {"filename": file.filename, "mime_type": mime_type, "size_bytes": len(audio_bytes)},
        result.model_dump(),
    )
    return result


@router.post(
    "/video",
    response_model=VideoSkillsResponse,
    responses=COMMON_ERROR_RESPONSES,
    summary="Summarize a library-skills video and generate MCQs",
)
async def summarize_library_video(
    file: UploadFile = File(..., description="Video file (mp4, webm, mov, avi, mpeg, mkv)."),
    user: TokenUser = Depends(_all_roles),
) -> VideoSkillsResponse:
    """Returns strict JSON: `{ summary, mcqs[] }`."""
    video_bytes, mime_type = await _read_validated_upload(
        file, ALLOWED_VIDEO_TYPES, settings.max_video_mb, "video"
    )
    result = await ai_client.analyze_video(video_bytes, mime_type, file.filename or "video.mp4")
    log_m1_request(
        "video",
        user.user_id,
        user.email,
        user.role.value,
        {"filename": file.filename, "mime_type": mime_type, "size_bytes": len(video_bytes)},
        result.model_dump(),
    )
    return result


@router.post(
    "/image",
    response_model=ImageIdentificationResponse,
    responses=COMMON_ERROR_RESPONSES,
    summary="Identify a book from a cover photo or catalogue card",
)
async def identify_book_image(
    file: UploadFile = File(..., description="Image file (jpg, jpeg, png, webp)."),
    user: TokenUser = Depends(_all_roles),
) -> ImageIdentificationResponse:
    """Returns strict JSON: `{ title, author, shelf_hint }`."""
    image_bytes, mime_type = await _read_validated_upload(
        file, ALLOWED_IMAGE_TYPES, settings.max_image_mb, "image"
    )
    result = await ai_client.analyze_image(image_bytes, mime_type)
    log_m1_request(
        "image",
        user.user_id,
        user.email,
        user.role.value,
        {"filename": file.filename, "mime_type": mime_type, "size_bytes": len(image_bytes)},
        result.model_dump(),
    )
    return result
