"""Voice management DTOs."""

from __future__ import annotations

from pydantic import BaseModel


class VoiceResponse(BaseModel):
    name: str
    label: str
    language: str
    transcript: str = ""
    embedding_file: str | None = None
    created_at: str = ""


class VoiceListResponse(BaseModel):
    voices: list[VoiceResponse]


class LanguagesResponse(BaseModel):
    languages: list[str]


class DeleteVoiceResponse(BaseModel):
    deleted: bool
    name: str
