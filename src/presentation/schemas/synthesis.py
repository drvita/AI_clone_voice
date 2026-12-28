"""Speech synthesis DTOs."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SynthesisRequest(BaseModel):
    voice_name: str = Field(..., min_length=1, max_length=64)
    text: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(..., min_length=1, max_length=32)


class SynthesisResponse(BaseModel):
    audio_id: str
    voice_name: str
    language: str
    text: str
    audio_url: str
    download_url: str
    created_at: str
