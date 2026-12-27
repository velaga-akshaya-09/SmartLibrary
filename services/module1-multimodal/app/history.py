from datetime import datetime, timezone
from typing import Any

import certifi
from pymongo import MongoClient

from app.config import settings

_client: MongoClient | None = None


def _get_collection():
    global _client
    if not settings.mongo_uri:
        return None
    if _client is None:
        kwargs: dict = {"serverSelectionTimeoutMS": 3000}
        if settings.mongo_uri.startswith("mongodb+srv://") or "tls=true" in settings.mongo_uri.lower():
            kwargs["tlsCAFile"] = certifi.where()
        _client = MongoClient(settings.mongo_uri, **kwargs)
    return _client[settings.mongo_db_name]["m1_requests"]


def log_m1_request(
    modality: str,
    user_id: str,
    user_email: str,
    user_role: str,
    input_meta: dict[str, Any],
    output: dict[str, Any],
) -> None:
    """Best-effort audit log of Module 1 calls to MongoDB."""
    try:
        col = _get_collection()
        if col is None:
            return
        col.insert_one(
            {
                "modality": modality,
                "user_id": user_id,
                "user_email": user_email,
                "user_role": user_role,
                "input": input_meta,
                "output": output,
                "created_at": datetime.now(timezone.utc),
            }
        )
    except Exception:
        # Never fail the user response just because analytics logging failed.
        pass
