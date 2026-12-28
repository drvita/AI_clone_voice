"""Business service orchestrating voice cloning, listing, and deletion."""

from __future__ import annotations

import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.data.protocols import ASREngine, StorageBackend, TTSEngine, VoiceRepositoryProtocol
from src.services.audio_normalizer import AudioNormalizerService
from src.services.exceptions import ConflictError, NotFoundError, ValidationError


class VoiceCloningService:
    """Coordinates audio normalization, ASR transcription, embedding extraction, and storage."""

    def __init__(
        self,
        *,
        storage: StorageBackend,
        repository: VoiceRepositoryProtocol,
        asr_engine: ASREngine,
        tts_engine: TTSEngine,
        normalizer: AudioNormalizerService,
        supported_languages: list[str],
    ) -> None:
        self._storage = storage
        self._repository = repository
        self._asr_engine = asr_engine
        self._tts_engine = tts_engine
        self._normalizer = normalizer
        self._supported_languages = list(supported_languages)

    def _safe_voice_name(self, name: str) -> str:
        try:
            return self._storage.sanitize_name(name)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    def _normalize_language(self, language: str | None) -> str:
        if not language or language.strip().lower() == "auto":
            return "auto"
        candidate = language.strip()
        for allowed in self._supported_languages:
            if allowed.lower() == candidate.lower():
                return allowed
        supported = ", ".join(self._supported_languages)
        raise ValidationError(f"Unsupported language '{candidate}'. Allowed: {supported}, auto.")

    @property
    def max_upload_bytes(self) -> int:
        return self._normalizer.max_upload_bytes

    def get_languages(self) -> list[str]:
        return list(self._supported_languages)

    def list_voices(self) -> list[dict[str, Any]]:
        return self._repository.list_voices()

    def clone_voice(
        self,
        *,
        name: str,
        label: str | None,
        language: str | None,
        filename: str,
        audio_bytes: bytes,
    ) -> dict[str, Any]:
        safe_name = self._safe_voice_name(name)
        if self._repository.exists(safe_name):
            raise ConflictError(f"Voice '{safe_name}' already exists.")

        normalized_lang = self._normalize_language(language)
        clean_label = (label or "").strip()[:80] or safe_name

        wav_bytes = self._normalizer.normalize_to_qwen_wav(filename, audio_bytes)

        with tempfile.TemporaryDirectory(prefix="vc_clone_") as tmp_dir:
            wav_path = Path(tmp_dir) / f"{safe_name}.wav"
            wav_path.write_bytes(wav_bytes)

            asr_lang = None if normalized_lang == "auto" else normalized_lang
            transcript = self._asr_engine.transcribe(str(wav_path), language=asr_lang)
            embedding = self._tts_engine.extract_embedding(str(wav_path), transcript)

        metadata = {
            "name": safe_name,
            "label": clean_label,
            "language": normalized_lang,
            "transcript": transcript,
            "created_at": datetime.now(UTC).isoformat(),
        }
        return self._repository.save_voice(safe_name, embedding, metadata)

    def delete_voice(self, name: str) -> None:
        safe_name = self._safe_voice_name(name)
        deleted = self._repository.delete_voice(safe_name)
        if not deleted:
            raise NotFoundError(f"Voice '{safe_name}' not found.")
