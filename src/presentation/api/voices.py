"""Voice cloning and management REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from src.config.dependencies import get_voice_cloning_service
from src.presentation.schemas.voices import (
    DeleteVoiceResponse,
    LanguagesResponse,
    VoiceListResponse,
    VoiceResponse,
)
from src.services.voice_cloning import VoiceCloningService

router = APIRouter(prefix="/api/v1/voices", tags=["voices"])


@router.get("", response_model=VoiceListResponse)
def list_voices(
    service: VoiceCloningService = Depends(get_voice_cloning_service),
) -> VoiceListResponse:
    """List all saved cloned voices."""
    records = service.list_voices()
    return VoiceListResponse(voices=[VoiceResponse(**item) for item in records])


@router.get("/languages", response_model=LanguagesResponse)
def list_languages(
    service: VoiceCloningService = Depends(get_voice_cloning_service),
) -> LanguagesResponse:
    """Return supported languages for cloning and synthesis."""
    return LanguagesResponse(languages=service.get_languages())


@router.post("/clone", response_model=VoiceResponse, status_code=status.HTTP_201_CREATED)
def clone_voice(
    name: str = Form(...),
    label: str = Form(""),
    language: str = Form("auto"),
    file: UploadFile = File(...),
    service: VoiceCloningService = Depends(get_voice_cloning_service),
) -> VoiceResponse:
    """Normalize uploaded audio, transcribe it with ASR, extract embedding, and persist voice."""
    audio_bytes = file.file.read(service.max_upload_bytes + 1)
    record = service.clone_voice(
        name=name,
        label=label,
        language=language,
        filename=file.filename or "audio.wav",
        audio_bytes=audio_bytes,
    )
    return VoiceResponse(**record)


@router.delete("/{name}", response_model=DeleteVoiceResponse)
def delete_voice(
    name: str,
    service: VoiceCloningService = Depends(get_voice_cloning_service),
) -> DeleteVoiceResponse:
    """Delete a saved cloned voice by safe identifier."""
    service.delete_voice(name)
    return DeleteVoiceResponse(deleted=True, name=name.strip())
