"""Unit tests for SPEC-001: storage safety, versioned repository, mock engines, and health."""

from __future__ import annotations

import io
import json
import sys
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from src.config.main import create_app
from src.config.settings import Settings
from src.data.engines.mock_engines import MockASREngine, MockTTSEngine
from src.data.storage import LocalStorageBackend, UnsafePathError
from src.data.voice_repository import (
    METADATA_SCHEMA_VERSION,
    VoiceRepository,
    downgrade_metadata_v1_to_v0,
    migrate_metadata,
)


def _make_storage(tmp_path: Path) -> LocalStorageBackend:
    return LocalStorageBackend(
        base_dir=tmp_path / "storage",
        saved_voices_dir=tmp_path / "saved_voices",
        generated_audio_dir=tmp_path / "generated_audio",
    )


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "   ",
        "..",
        "../etc/passwd",
        "../../secret",
        "foo/bar",
        "foo\\bar",
        "voice name",
        "voice$name",
        "a" * 65,
        ".hidden",
    ],
)
def test_storage_rejects_path_traversal_names(tmp_path: Path, bad_name: str) -> None:
    storage = _make_storage(tmp_path)
    with pytest.raises(UnsafePathError):
        storage.sanitize_name(bad_name)


@pytest.mark.parametrize(
    "bad_filename",
    [
        "../metadata.json",
        "../../etc/passwd",
        "sub/file.wav",
        "sub\\file.wav",
        ".secret",
        "file\x00.wav",
    ],
)
def test_storage_rejects_path_traversal_filenames(tmp_path: Path, bad_filename: str) -> None:
    storage = _make_storage(tmp_path)
    with pytest.raises(UnsafePathError):
        storage.resolve_safe_path("saved_voices", bad_filename)


def test_storage_rejects_symlink_escape(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    link = storage.saved_voices_dir / "escape.txt"
    link.symlink_to(outside)

    with pytest.raises(UnsafePathError):
        storage.resolve_safe_path("saved_voices", "escape.txt")


def test_storage_roundtrip_and_generated_audio(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    assert storage.is_accessible() is True

    storage.save_generated_audio("audio-001", b"RIFFdemo")
    assert storage.get_generated_audio("audio-001") == b"RIFFdemo"
    assert storage.delete_file("generated_audio", "audio-001.wav") is True
    assert storage.delete_file("generated_audio", "audio-001.wav") is False


def test_metadata_migration_expand_contract_reversible() -> None:
    legacy_v0 = {
        "studio_narrator": {
            "name": "studio_narrator",
            "label": "Studio Narrator",
            "language": "English",
        }
    }
    migrated = migrate_metadata(legacy_v0)
    assert migrated["schema_version"] == METADATA_SCHEMA_VERSION
    assert "studio_narrator" in migrated["voices"]

    downgraded = downgrade_metadata_v1_to_v0(migrated)
    assert downgraded == legacy_v0


def test_voice_repository_crud_and_legacy_auto_migration(tmp_path: Path) -> None:
    storage = _make_storage(tmp_path)
    legacy_index = {
        "demo_host": {
            "name": "demo_host",
            "label": "Demo Host",
            "language": "Spanish",
            "created_at": "2026-01-01T00:00:00+00:00",
        }
    }
    storage.save_bytes(
        "saved_voices",
        "metadata.json",
        json.dumps(legacy_index).encode("utf-8"),
    )

    repo = VoiceRepository(storage, use_mock_serialization=True)
    voices = repo.list_voices()
    assert len(voices) == 1
    assert voices[0]["name"] == "demo_host"

    persisted = json.loads(storage.read_bytes("saved_voices", "metadata.json").decode("utf-8"))
    assert persisted["schema_version"] == METADATA_SCHEMA_VERSION

    saved = repo.save_voice(
        name="studio_narrator",
        embedding={"mock": True, "digest": "1234567890abcdef"},
        metadata={
            "label": "Studio Narrator",
            "language": "English",
            "transcript": "Hello studio",
            "created_at": "2026-12-28T00:00:00+00:00",
        },
    )
    assert saved["name"] == "studio_narrator"
    assert repo.exists("studio_narrator") is True

    embedding, meta = repo.get_voice("studio_narrator")
    assert embedding["digest"] == "1234567890abcdef"
    assert meta["transcript"] == "Hello studio"

    assert repo.delete_voice("studio_narrator") is True
    assert repo.exists("studio_narrator") is False
    with pytest.raises(FileNotFoundError):
        repo.get_voice("studio_narrator")


def test_mock_engines_deterministic_and_valid_wav() -> None:
    asr = MockASREngine(device="cpu")
    tts = MockTTSEngine(device="cpu", sample_rate=24000)
    asr.load_model()
    tts.load_model()

    t1 = asr.transcribe("/tmp/sample_ref.wav", language="Spanish")
    t2 = asr.transcribe("/tmp/sample_ref.wav", language="Spanish")
    assert t1 == t2
    assert "mock:Spanish" in t1

    emb = tts.extract_embedding("/tmp/sample_ref.wav", t1)
    wav_bytes = tts.generate_audio(emb, "Testing mock synthesis", "Spanish")

    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 24000
        assert wf.getnframes() > 0


def test_health_endpoint_mock_mode_without_torch(tmp_path: Path) -> None:
    settings = Settings(
        mock_models=True,
        storage_dir=tmp_path / "storage",
        saved_voices_dir=tmp_path / "saved_voices",
        generated_audio_dir=tmp_path / "generated_audio",
        models_dir=tmp_path / "models",
    )
    app = create_app(settings)
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["mode"] == "mock"
        assert payload["device"] == "cpu"
        assert payload["storage_accessible"] is True
        assert payload["asr_model"] == "Qwen/Qwen3-ASR-0.6B"
        assert payload["tts_model"] == "Qwen/Qwen3-TTS-12Hz-1.7B-Base"

    assert "torch" not in sys.modules
