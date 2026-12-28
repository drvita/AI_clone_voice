"""Dependency injection providers wiring data layer into services and routers."""

from __future__ import annotations

from fastapi import Request

from src.config.settings import Settings
from src.data.engines.mock_engines import MockASREngine, MockTTSEngine
from src.data.engines.qwen_asr import QwenASREngine
from src.data.engines.qwen_tts import QwenTTSEngine
from src.data.protocols import ASREngine, StorageBackend, TTSEngine, VoiceRepositoryProtocol
from src.data.storage import LocalStorageBackend
from src.data.voice_repository import VoiceRepository


def build_storage_backend(settings: Settings) -> LocalStorageBackend:
    return LocalStorageBackend(
        base_dir=settings.storage_dir,
        saved_voices_dir=settings.saved_voices_dir,
        generated_audio_dir=settings.generated_audio_dir,
    )


def build_voice_repository(
    storage: StorageBackend,
    settings: Settings,
) -> VoiceRepository:
    return VoiceRepository(
        storage=storage,
        use_mock_serialization=settings.mock_models,
    )


def build_engines(settings: Settings) -> tuple[ASREngine, TTSEngine]:
    if settings.mock_models:
        return (
            MockASREngine(device="cpu"),
            MockTTSEngine(device="cpu", sample_rate=settings.target_sample_rate),
        )
    return (
        QwenASREngine(model_name=settings.asr_model_name, models_dir=settings.models_dir),
        QwenTTSEngine(model_name=settings.tts_model_name, models_dir=settings.models_dir),
    )


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_storage_backend(request: Request) -> StorageBackend:
    return request.app.state.storage


def get_voice_repository(request: Request) -> VoiceRepositoryProtocol:
    return request.app.state.voice_repository


def get_asr_engine(request: Request) -> ASREngine:
    return request.app.state.asr_engine


def get_tts_engine(request: Request) -> TTSEngine:
    return request.app.state.tts_engine
