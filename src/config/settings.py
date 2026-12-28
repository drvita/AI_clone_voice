"""Environment-driven application settings (12-Factor)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables and optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mock_models: bool = False
    models_dir: Path = PROJECT_ROOT / "models"
    storage_dir: Path = PROJECT_ROOT / "storage"
    saved_voices_dir: Path = PROJECT_ROOT / "saved_voices"
    generated_audio_dir: Path = PROJECT_ROOT / "generated_audio"

    asr_model_name: str = "Qwen/Qwen3-ASR-0.6B"
    tts_model_name: str = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"

    target_sample_rate: int = 24000
    max_upload_mb: int = 25
    supported_audio_formats: str = "mp3,wav,m4a,ogg,webm"
    supported_languages: str = "Spanish,English,French,Portuguese,Italian"
    allowed_cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    @property
    def audio_formats_list(self) -> list[str]:
        return [
            ext.strip().lower().lstrip(".")
            for ext in self.supported_audio_formats.split(",")
            if ext.strip()
        ]

    @property
    def languages_list(self) -> list[str]:
        return [lang.strip() for lang in self.supported_languages.split(",") if lang.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_cors_origins.split(",") if origin.strip()]
