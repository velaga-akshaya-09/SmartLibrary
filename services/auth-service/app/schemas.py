from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from common.auth import Role


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=100, json_schema_extra={"example": "Asha Rao"})
    email: EmailStr = Field(..., json_schema_extra={"example": "asha@smartlibrary.edu"})
    password: str = Field(..., min_length=8, max_length=128, json_schema_extra={"example": "StrongPass@123"})
    role: Role = Field(default=Role.STUDENT, description="User role: student, librarian, or admin.")


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(..., json_schema_extra={"example": "student@smartlibrary.edu"})
    password: str = Field(..., min_length=1, json_schema_extra={"example": "Student@123"})


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(..., min_length=10)


class UserPublic(BaseModel):
    id: str
    name: str
    email: str
    role: Role
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserPublic


class MessageResponse(BaseModel):
    message: str


class BorrowingRecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(..., description="ID of the borrower.")
    isbn: str = Field(..., min_length=5, max_length=32)
    book_title: str = Field(..., min_length=1, max_length=200)
    author: str = Field(..., min_length=1, max_length=150)
    due_date: datetime
    status: Literal["borrowed", "returned", "overdue"] = "borrowed"


class BorrowingRecordResponse(BaseModel):
    id: str
    user_id: str
    user_email: str
    isbn: str
    book_title: str
    author: str
    borrowed_at: datetime
    due_date: datetime
    returned_at: datetime | None = None
    status: Literal["borrowed", "returned", "overdue"]


class CatalogueBookResponse(BaseModel):
    id: str
    isbn: str
    title: str
    author: str
    subject: str
    shelf_hint: str
    level: Literal["beginner", "intermediate", "advanced", "general"]
    abstract: str
    total_copies: int
    available_copies: int
    tags: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    mongo_connected: bool
    database: str
