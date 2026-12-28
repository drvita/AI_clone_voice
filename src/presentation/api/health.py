"""Health check endpoint reporting engine mode, device, and storage readiness."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["health"])


class HealthResponse(BaseModel):
    status: str
    mode: str
    device: str
    storage_accessible: bool
    asr_model: str
    tts_model: str


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    """Return operational status of storage and loaded ASR/TTS engines."""
    settings = getattr(request.app.state, "settings", None)
    storage = getattr(request.app.state, "storage", None)
    asr_engine = getattr(request.app.state, "asr_engine", None)
    tts_engine = getattr(request.app.state, "tts_engine", None)

    storage_ok = bool(storage.is_accessible()) if storage is not None else False
    engines_ok = asr_engine is not None and tts_engine is not None
    fallback_mode = "mock" if (settings and settings.mock_models) else "real"
    mode = asr_engine.mode if asr_engine is not None else fallback_mode
    device = asr_engine.device if asr_engine is not None else "cpu"

    return HealthResponse(
        status="ok" if (storage_ok and engines_ok) else "degraded",
        mode=mode,
        device=device,
        storage_accessible=storage_ok,
        asr_model=settings.asr_model_name if settings else "",
        tts_model=settings.tts_model_name if settings else "",
    )
