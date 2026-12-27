from datetime import datetime, timezone

import jwt
from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from pymongo.errors import DuplicateKeyError

from app.db import get_db
from app.schemas import (
    BorrowingRecordCreate,
    BorrowingRecordResponse,
    CatalogueBookResponse,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserPublic,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from common.auth import Role, TokenUser, require_roles
from common.errors import AppError, ErrorResponse

router = APIRouter(prefix="/api/auth", tags=["Auth & Borrowing History"])

ERROR_RESPONSES = {
    400: {"model": ErrorResponse},
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
}


def _to_user_public(doc: dict) -> UserPublic:
    return UserPublic(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=Role(doc["role"]),
        created_at=doc["created_at"],
    )


def _issue_token_pair(user_doc: dict) -> TokenResponse:
    db = get_db()
    user_id = str(user_doc["_id"])
    email = user_doc["email"]
    role = Role(user_doc["role"])

    access_token, expires_in = create_access_token(user_id, email, role)
    refresh_token, jti, refresh_exp = create_refresh_token(user_id, email, role)

    db.refresh_tokens.insert_one(
        {
            "jti": jti,
            "user_id": user_id,
            "revoked": False,
            "expires_at": refresh_exp,
            "created_at": datetime.now(timezone.utc),
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        user=_to_user_public(user_doc),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
    summary="Register a new library user and issue JWT tokens",
)
def register(payload: RegisterRequest) -> TokenResponse:
    db = get_db()
    now = datetime.now(timezone.utc)
    user_doc = {
        "name": payload.name.strip(),
        "email": payload.email.lower().strip(),
        "password_hash": hash_password(payload.password),
        "role": payload.role.value,
        "created_at": now,
    }
    try:
        result = db.users.insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise AppError(
            code="EMAIL_EXISTS",
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
        ) from exc

    user_doc["_id"] = result.inserted_id
    return _issue_token_pair(user_doc)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses=ERROR_RESPONSES,
    summary="Login with email and password to get access + refresh JWT tokens",
)
def login(payload: LoginRequest) -> TokenResponse:
    db = get_db()
    email = payload.email.lower().strip()
    user_doc = db.users.find_one({"email": email})
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return _issue_token_pair(user_doc)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses=ERROR_RESPONSES,
    summary="Rotate refresh token and get a new access + refresh token pair",
)
def refresh_tokens(payload: RefreshRequest) -> TokenResponse:
    db = get_db()
    try:
        claims = decode_refresh_token(payload.refresh_token)
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            code="REFRESH_TOKEN_EXPIRED",
            message="Refresh token has expired. Please login again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(
            code="INVALID_REFRESH_TOKEN",
            message="Invalid refresh token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if claims.get("type") != "refresh":
        raise AppError(
            code="WRONG_TOKEN_TYPE",
            message="A refresh token is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    jti = claims.get("jti")
    user_id = claims.get("sub")
    stored = db.refresh_tokens.find_one({"jti": jti, "user_id": user_id})
    if not stored or stored.get("revoked"):
        raise AppError(
            code="REFRESH_TOKEN_REVOKED",
            message="Refresh token has been revoked or already used.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Rotate: revoke the old refresh token before issuing a fresh pair.
    db.refresh_tokens.update_one({"_id": stored["_id"]}, {"$set": {"revoked": True}})

    if not ObjectId.is_valid(str(user_id)):
        raise AppError(
            code="USER_NOT_FOUND",
            message="User account not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    user_doc = db.users.find_one({"_id": ObjectId(user_id)})
    if not user_doc:
        raise AppError(
            code="USER_NOT_FOUND",
            message="User account not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _issue_token_pair(user_doc)


@router.post(
    "/logout",
    response_model=MessageResponse,
    responses=ERROR_RESPONSES,
    summary="Revoke a refresh token (logout)",
)
def logout(payload: RefreshRequest) -> MessageResponse:
    db = get_db()
    try:
        claims = decode_refresh_token(payload.refresh_token)
        jti = claims.get("jti")
        if jti:
            db.refresh_tokens.update_one({"jti": jti}, {"$set": {"revoked": True}})
    except jwt.InvalidTokenError:
        pass
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserPublic,
    responses=ERROR_RESPONSES,
    summary="Get the currently authenticated user profile",
)
def get_me(
    current_user: TokenUser = Depends(require_roles(Role.STUDENT, Role.LIBRARIAN, Role.ADMIN)),
) -> UserPublic:
    db = get_db()
    if not ObjectId.is_valid(current_user.user_id):
        raise AppError(
            code="USER_NOT_FOUND",
            message="User not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    doc = db.users.find_one({"_id": ObjectId(current_user.user_id)})
    if not doc:
        raise AppError(
            code="USER_NOT_FOUND",
            message="User not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _to_user_public(doc)


@router.get(
    "/borrowing-history",
    response_model=list[BorrowingRecordResponse],
    responses=ERROR_RESPONSES,
    summary="Protected borrowing history (student sees own; librarian/admin see all or filter)",
)
def get_borrowing_history(
    user_id: str | None = Query(default=None, description="Optional user filter (librarian/admin only)."),
    current_user: TokenUser = Depends(require_roles(Role.STUDENT, Role.LIBRARIAN, Role.ADMIN)),
) -> list[BorrowingRecordResponse]:
    db = get_db()
    if current_user.role == Role.STUDENT:
        if user_id and user_id != current_user.user_id:
            raise AppError(
                code="FORBIDDEN",
                message="Students can only access their own borrowing history.",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        query = {"user_id": current_user.user_id}
    else:
        query = {"user_id": user_id} if user_id else {}

    records = []
    for doc in db.borrowing_history.find(query).sort("borrowed_at", -1):
        records.append(
            BorrowingRecordResponse(
                id=str(doc["_id"]),
                user_id=doc["user_id"],
                user_email=doc["user_email"],
                isbn=doc["isbn"],
                book_title=doc["book_title"],
                author=doc["author"],
                borrowed_at=doc["borrowed_at"],
                due_date=doc["due_date"],
                returned_at=doc.get("returned_at"),
                status=doc["status"],
            )
        )
    return records


@router.post(
    "/borrowing-history",
    response_model=BorrowingRecordResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERROR_RESPONSES,
    summary="Create a borrowing record (librarian or admin only)",
)
def create_borrowing_record(
    payload: BorrowingRecordCreate,
    _staff: TokenUser = Depends(require_roles(Role.LIBRARIAN, Role.ADMIN)),
) -> BorrowingRecordResponse:
    db = get_db()
    if not ObjectId.is_valid(payload.user_id):
        raise AppError(
            code="INVALID_USER_ID",
            message="Provided user_id is not a valid ObjectId.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    borrower = db.users.find_one({"_id": ObjectId(payload.user_id)})
    if not borrower:
        raise AppError(
            code="USER_NOT_FOUND",
            message="Borrower account not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    doc = {
        "user_id": payload.user_id,
        "user_email": borrower["email"],
        "isbn": payload.isbn.strip(),
        "book_title": payload.book_title.strip(),
        "author": payload.author.strip(),
        "borrowed_at": datetime.now(timezone.utc),
        "due_date": payload.due_date,
        "returned_at": datetime.now(timezone.utc) if payload.status == "returned" else None,
        "status": payload.status,
    }
    res = db.borrowing_history.insert_one(doc)
    return BorrowingRecordResponse(id=str(res.inserted_id), **doc)


@router.get(
    "/users",
    response_model=list[UserPublic],
    responses=ERROR_RESPONSES,
    summary="List all registered users (admin only)",
)
def list_users(
    _admin: TokenUser = Depends(require_roles(Role.ADMIN)),
) -> list[UserPublic]:
    db = get_db()
    return [_to_user_public(doc) for doc in db.users.find().sort("created_at", -1)]


@router.get(
    "/catalogue",
    response_model=list[CatalogueBookResponse],
    responses=ERROR_RESPONSES,
    summary="List seeded library catalogue records from MongoDB",
)
def list_catalogue(
    subject: str | None = Query(default=None, description="Optional subject filter."),
    _user: TokenUser = Depends(require_roles(Role.STUDENT, Role.LIBRARIAN, Role.ADMIN)),
) -> list[CatalogueBookResponse]:
    db = get_db()
    query = {"subject": {"$regex": subject, "$options": "i"}} if subject else {}
    books = []
    for doc in db.catalogue.find(query).sort("title", 1):
        books.append(
            CatalogueBookResponse(
                id=str(doc["_id"]),
                isbn=doc["isbn"],
                title=doc["title"],
                author=doc["author"],
                subject=doc["subject"],
                shelf_hint=doc["shelf_hint"],
                level=doc["level"],
                abstract=doc["abstract"],
                total_copies=doc["total_copies"],
                available_copies=doc["available_copies"],
                tags=doc.get("tags", []),
            )
        )
    return books
