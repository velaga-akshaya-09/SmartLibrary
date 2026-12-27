from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class BookRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, description="Recommended book title.")
    author: str = Field(..., min_length=1, description="Author name(s).")
    reason: str = Field(..., min_length=1, description="Short explanation of why this book fits.")


class MCQItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1, description="Multiple-choice question.")
    options: list[str] = Field(..., min_length=4, max_length=4, description="Exactly four answer options.")
    answer: str = Field(..., min_length=1, description="Exact text of the correct option.")
    explanation: str = Field(..., min_length=1, description="Brief explanation of the correct answer.")


# --- Request Schema ---


class TextQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        ...,
        min_length=2,
        max_length=500,
        description="Topic or book name to get recommendations for.",
        json_schema_extra={"example": "Introduction to Deep Learning for university students"},
    )


# --- Required Module 1 Output Schemas ---


class TextRecommendationResponse(BaseModel):
    """Required JSON schema for Text modality."""

    model_config = ConfigDict(extra="forbid")

    recommendations: list[BookRecommendation] = Field(
        ..., description="List of recommended books for the topic or book query."
    )
    summary: str = Field(..., description="Concise overview of the topic or book.")
    level: Literal["beginner", "intermediate", "advanced", "general"] = Field(
        ..., description="Suggested reading difficulty level."
    )


class AudioRecommendationResponse(BaseModel):
    """Required JSON schema for Audio modality."""

    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(..., description="Accurate transcript of the spoken request.")
    topic: str = Field(..., description="Main library topic or book interest extracted from audio.")
    recommendations: list[BookRecommendation] = Field(
        ..., description="Recommended books matching the spoken request."
    )


class VideoSkillsResponse(BaseModel):
    """Required JSON schema for Video modality."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(..., description="Concise summary of the library-skills video.")
    mcqs: list[MCQItem] = Field(..., description="Multiple-choice quiz questions based on the video.")


class ImageIdentificationResponse(BaseModel):
    """Required JSON schema for Image modality."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., description="Identified book title from cover or catalogue card.")
    author: str = Field(..., description="Identified author(s) or 'Unknown' if illegible.")
    shelf_hint: str = Field(
        ..., description="Suggested Dewey/library section or shelf location hint."
    )


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    gemini_configured: bool
    model: str
    auth_enabled: bool
