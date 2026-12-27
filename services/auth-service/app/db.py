import certifi
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.config import settings

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        kwargs: dict = {"serverSelectionTimeoutMS": 8000}
        # Atlas (mongodb+srv://) requires TLS; supply certifi CA bundle cleanly on Windows/Linux.
        if settings.mongo_uri.startswith("mongodb+srv://") or "tls=true" in settings.mongo_uri.lower():
            kwargs["tlsCAFile"] = certifi.where()
        _client = MongoClient(settings.mongo_uri, **kwargs)
    return _client


def get_db() -> Database:
    return get_client()[settings.mongo_db_name]


def ensure_indexes() -> None:
    db = get_db()
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.refresh_tokens.create_index([("jti", ASCENDING)], unique=True)
    db.refresh_tokens.create_index([("user_id", ASCENDING)])
    db.borrowing_history.create_index([("user_id", ASCENDING)])
    db.catalogue.create_index([("isbn", ASCENDING)], unique=True)


def ping_mongo() -> bool:
    try:
        get_client().admin.command("ping")
        return True
    except Exception:
        return False
