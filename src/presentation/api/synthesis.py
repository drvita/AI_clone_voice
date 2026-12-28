"""Speech synthesis and audio streaming/download endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from src.config.dependencies import get_speech_synthesis_service
from src.presentation.schemas.synthesis import SynthesisRequest, SynthesisResponse
from src.services.speech_synthesis import SpeechSynthesisService

router = APIRouter(prefix="/api/v1/synthesis", tags=["synthesis"])


@router.post("", response_model=SynthesisResponse)
def synthesize_speech(
    payload: SynthesisRequest,
    service: SpeechSynthesisService = Depends(get_speech_synthesis_service),
) -> SynthesisResponse:
    """Generate WAV speech for the requested voice, text, and language."""
    result = service.synthesize(
        voice_name=payload.voice_name,
        text=payload.text,
        language=payload.language,
    )
    return SynthesisResponse(**result)


@router.get("/{audio_id}/audio")
def get_synthesized_audio(
    audio_id: str,
    download: int = Query(default=0, ge=0, le=1),
    service: SpeechSynthesisService = Depends(get_speech_synthesis_service),
) -> Response:
    """Serve synthesized WAV inline for playback or as attachment when download=1."""
    safe_id, wav_bytes = service.get_generated_audio(audio_id)
    disposition = f'attachment; filename="{safe_id}.wav"' if download == 1 else "inline"
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Content-Disposition": disposition},
    )
