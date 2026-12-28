# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-28

### Added
- Strict 3-tier modular monolith architecture (`src/presentation/`, `src/services/`, `src/data/`, `src/config/`) enforced by `import-linter` in `pyproject.toml`.
- `LocalStorageBackend` with strict identifier/filename sanitization and `Path.resolve().is_relative_to(...)` protection against path traversal and symlink escapes.
- Versioned `VoiceRepository` (`metadata.json` with `schema_version: 1`) and reversible Expand & Contract migration helpers.
- `Protocol`-based ASR/TTS engines with lazy real Qwen3 implementations (`QwenASREngine`, `QwenTTSEngine`) and deterministic CI mocks (`MockASREngine`, `MockTTSEngine`) via `MOCK_MODELS=true`.
- `AudioNormalizerService` converting `.wav`, `.mp3`, `.m4a`, `.ogg`, and `.webm` uploads to mono 16-bit PCM WAV with size and extension validation.
- REST API v1 endpoints (`/api/health`, `/api/v1/voices`, `/api/v1/voices/languages`, `/api/v1/voices/clone`, `/api/v1/voices/{name}`, `/api/v1/synthesis`, `/api/v1/synthesis/{audio_id}/audio`) with domain error mapping (`400`, `404`, `409`).
- Mobile-first flat DAW web UI served directly by FastAPI (`static/`), featuring voice cloning (upload/record), synthesis playback, WAV download, and Web Share / clipboard link sharing.
- Apache License 2.0 (`LICENSE`), `.env.example`, optional root `Dockerfile` and `docker-compose.yml`, and unit/integration test suite.

### Removed
- Legacy `api_tts/` directory (including `Tutorial.ipynb`), replaced by `src/`.
- Legacy `frontend/` Next.js application, replaced by zero-build `static/` UI.
- Legacy `live/` real-time CLI utility.

### Security
- Enforced strict input sanitization (`^[a-zA-Z0-9_-]{1,64}\Z`), bounded upload reading, `shell=False` FFmpeg invocation with timeout, safe `Content-Disposition` headers, and zero `innerHTML` usage in the web UI.

[Unreleased]: https://github.com/drvita/AI_clone_voice/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/drvita/AI_clone_voice/releases/tag/v1.0.0
