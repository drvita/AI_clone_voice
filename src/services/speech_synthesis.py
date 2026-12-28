"""Business service orchestrating speech synthesis and generated audio retrieval."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from src.data.protocols import StorageBackend, TTSEngine, VoiceRepositoryProtocol
from src.services.exceptions import NotFoundError, ValidationError


class SpeechSynthesisService:
    """Synthesizes speech using cloned voices and stores shareable WAV artifacts."""

    def __init__(
        self,
        *,
        storage: StorageBackend,
        repository: VoiceRepositoryProtocol,
        tts_engine: TTSEngine,
        supported_languages: list[str],
        max_text_length: int = 2000,
    ) -> None:
        self._storage = storage
        self._repository = repository
        self._tts_engine = tts_engine
        self._supported_languages = list(supported_languages)
        self._max_text_length = max_text_length

    def _safe_id(self, value: str) -> str:
        try:
            return self._storage.sanitize_name(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    def _validate_language(self, language: str) -> str:
        candidate = (language or "").strip()
        for allowed in self._supported_languages:
            if allowed.lower() == candidate.lower():
                return allowed
        supported = ", ".join(self._supported_languages)
        raise ValidationError(f"Unsupported language '{candidate}'. Allowed: {supported}.")

    def synthesize(
        self,
        *,
        voice_name: str,
        text: str,
        language: str,
    ) -> dict[str, Any]:
        safe_voice = self._safe_id(voice_name)
        clean_text = (text or "").strip()
        if not clean_text:
            raise ValidationError("Text to synthesize must not be empty.")
        if len(clean_text) > self._max_text_length:
            raise ValidationError(
                f"Text exceeds maximum allowed length of {self._max_text_length} characters."
            )

        valid_language = self._validate_language(language)

        try:
            embedding, _ = self._repository.get_voice(safe_voice)
        except FileNotFoundError as exc:
            raise NotFoundError(f"Voice '{safe_voice}' not found.") from exc

        wav_bytes = self._tts_engine.generate_audio(embedding, clean_text, valid_language)
        audio_id = uuid.uuid4().hex
        self._storage.save_generated_audio(audio_id, wav_bytes)

        return {
            "audio_id": audio_id,
            "voice_name": safe_voice,
            "language": valid_language,
            "text": clean_text,
            "audio_url": f"/api/v1/synthesis/{audio_id}/audio",
            "download_url": f"/api/v1/synthesis/{audio_id}/audio?download=1",
            "created_at": datetime.now(UTC).isoformat(),
        }

    def get_generated_audio(self, audio_id: str) -> tuple[str, bytes]:
        safe_audio_id = self._safe_id(audio_id)
        try:
            wav_bytes = self._storage.get_generated_audio(safe_audio_id)
        except FileNotFoundError as exc:
            raise NotFoundError(f"Generated audio '{safe_audio_id}' not found.") from exc
        return safe_audio_id, wav_bytes
