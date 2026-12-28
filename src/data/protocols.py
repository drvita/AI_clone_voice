"""Protocols defining contracts for ASR/TTS engines, storage, and repositories."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ASREngine(Protocol):
    """Contract for Automatic Speech Recognition engines."""

    device: str
    mode: str

    def load_model(self) -> None:
        """Load or initialize the ASR model."""

    def transcribe(self, audio_path: str, language: str | None = None) -> str:
        """Transcribe an audio file into text."""


@runtime_checkable
class TTSEngine(Protocol):
    """Contract for Text-to-Speech and voice cloning engines."""

    device: str
    mode: str

    def load_model(self) -> None:
        """Load or initialize the TTS model."""

    def extract_embedding(self, ref_audio_path: str, ref_text: str) -> Any:
        """Extract a reusable voice-clone embedding/prompt from reference audio."""

    def generate_audio(self, embedding: Any, text: str, language: str) -> bytes:
        """Synthesize speech as WAV bytes from text and a voice embedding."""


@runtime_checkable
class StorageBackend(Protocol):
    """Contract for safe file storage operations."""

    base_dir: Path

    def is_accessible(self) -> bool:
        """Return True if the backing storage is readable and writable."""

    def sanitize_name(self, name: str) -> str:
        """Validate and normalize an identifier (anti-path traversal)."""

    def resolve_safe_path(self, subdir: str, filename: str) -> Path:
        """Resolve a path guaranteed to stay inside base_dir/subdir."""

    def save_bytes(self, subdir: str, filename: str, data: bytes) -> Path:
        """Write raw bytes to a safe path inside storage."""

    def read_bytes(self, subdir: str, filename: str) -> bytes:
        """Read raw bytes from a safe path inside storage."""

    def delete_file(self, subdir: str, filename: str) -> bool:
        """Delete a file at a safe path. Returns True if it existed."""

    def exists(self, subdir: str, filename: str) -> bool:
        """Return True if the file exists at the safe path."""

    def save_generated_audio(self, audio_id: str, wav_bytes: bytes) -> Path:
        """Persist synthesized WAV bytes under a safe UUID-like audio identifier."""

    def get_generated_audio(self, audio_id: str) -> bytes:
        """Read previously synthesized WAV bytes by identifier."""


@runtime_checkable
class VoiceRepositoryProtocol(Protocol):
    """Contract for persisting voice embeddings and versioned metadata."""

    def save_voice(
        self,
        name: str,
        embedding: Any,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        """Persist voice embedding and metadata, returning the saved record."""

    def get_voice(self, name: str) -> tuple[Any, dict[str, Any]]:
        """Load voice embedding and metadata for the given voice name."""

    def list_voices(self) -> list[dict[str, Any]]:
        """Return metadata records for all saved voices."""

    def delete_voice(self, name: str) -> bool:
        """Delete a voice embedding and its metadata record."""

    def exists(self, name: str) -> bool:
        """Return True if a voice with the given name exists."""
