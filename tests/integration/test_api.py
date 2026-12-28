"""Integration tests for SPEC-002 REST API flow with MOCK_MODELS=true."""

from __future__ import annotations

import io
import math
import struct
import wave
from pathlib import Path

from fastapi.testclient import TestClient
from src.config.main import create_app
from src.config.settings import Settings


def _make_sample_wav(duration_s: float = 0.2, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    num_frames = int(duration_s * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(num_frames):
            sample = int(8000 * math.sin(2.0 * math.pi * 440.0 * (i / sample_rate)))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def _make_app(tmp_path: Path, max_upload_mb: int = 25):
    settings = Settings(
        mock_models=True,
        storage_dir=tmp_path / "storage",
        saved_voices_dir=tmp_path / "saved_voices",
        generated_audio_dir=tmp_path / "generated_audio",
        models_dir=tmp_path / "models",
        max_upload_mb=max_upload_mb,
    )
    return create_app(settings)


def test_full_voice_clone_and_synthesis_flow(tmp_path: Path) -> None:
    wav_bytes = _make_sample_wav()
    with TestClient(_make_app(tmp_path)) as client:
        # Languages endpoint
        lang_resp = client.get("/api/v1/voices/languages")
        assert lang_resp.status_code == 200
        assert "Spanish" in lang_resp.json()["languages"]
        assert "English" in lang_resp.json()["languages"]

        # Clone
        clone_resp = client.post(
            "/api/v1/voices/clone",
            data={"name": "studio_narrator", "label": "Studio Narrator", "language": "English"},
            files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        )
        assert clone_resp.status_code == 201
        cloned = clone_resp.json()
        assert cloned["name"] == "studio_narrator"
        assert cloned["label"] == "Studio Narrator"
        assert cloned["language"] == "English"
        assert "[mock:English]" in cloned["transcript"]

        # Duplicate conflict
        dup_resp = client.post(
            "/api/v1/voices/clone",
            data={"name": "studio_narrator", "label": "Dup", "language": "English"},
            files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        )
        assert dup_resp.status_code == 409

        # List
        list_resp = client.get("/api/v1/voices")
        assert list_resp.status_code == 200
        voices = list_resp.json()["voices"]
        assert len(voices) == 1
        assert voices[0]["name"] == "studio_narrator"

        # Synthesize
        synth_resp = client.post(
            "/api/v1/synthesis",
            json={
                "voice_name": "studio_narrator",
                "text": "Welcome to Qwen3 Voice Cloning Studio.",
                "language": "English",
            },
        )
        assert synth_resp.status_code == 200
        synth = synth_resp.json()
        assert synth["voice_name"] == "studio_narrator"
        audio_url = synth["audio_url"]
        download_url = synth["download_url"]

        # Stream audio inline
        audio_resp = client.get(audio_url)
        assert audio_resp.status_code == 200
        assert audio_resp.headers["content-type"] == "audio/wav"
        assert audio_resp.headers["content-disposition"] == "inline"
        with wave.open(io.BytesIO(audio_resp.content), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
            assert wf.getnframes() > 0

        # Download audio as attachment
        dl_resp = client.get(download_url)
        assert dl_resp.status_code == 200
        assert "attachment;" in dl_resp.headers["content-disposition"]
        assert ".wav" in dl_resp.headers["content-disposition"]

        # Delete
        del_resp = client.delete("/api/v1/voices/studio_narrator")
        assert del_resp.status_code == 200
        assert del_resp.json() == {"deleted": True, "name": "studio_narrator"}

        # Delete missing -> 404
        assert client.delete("/api/v1/voices/studio_narrator").status_code == 404

        # List empty
        assert client.get("/api/v1/voices").json()["voices"] == []


def test_clone_validation_rejects_bad_inputs(tmp_path: Path) -> None:
    wav_bytes = _make_sample_wav()
    with TestClient(_make_app(tmp_path)) as client:
        # Path traversal name
        bad_name = client.post(
            "/api/v1/voices/clone",
            data={"name": "../evil", "label": "Evil", "language": "English"},
            files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        )
        assert bad_name.status_code == 400

        # Empty file
        empty_file = client.post(
            "/api/v1/voices/clone",
            data={"name": "demo_host", "label": "Demo", "language": "Spanish"},
            files={"file": ("sample.wav", b"", "audio/wav")},
        )
        assert empty_file.status_code == 400

        # Unsupported format
        bad_ext = client.post(
            "/api/v1/voices/clone",
            data={"name": "demo_host", "label": "Demo", "language": "Spanish"},
            files={"file": ("malware.exe", b"MZ1234", "application/octet-stream")},
        )
        assert bad_ext.status_code == 400

        # Unsupported language
        bad_lang = client.post(
            "/api/v1/voices/clone",
            data={"name": "demo_host", "label": "Demo", "language": "Klingon"},
            files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        )
        assert bad_lang.status_code == 400

        # Missing voice for synthesis -> 404
        missing_synth = client.post(
            "/api/v1/synthesis",
            json={"voice_name": "nonexistent", "text": "Hello", "language": "English"},
        )
        assert missing_synth.status_code == 404

        # Missing generated audio -> 404
        assert client.get("/api/v1/synthesis/doesnotexist/audio").status_code == 404


def test_clone_rejects_oversized_upload(tmp_path: Path) -> None:
    with TestClient(_make_app(tmp_path, max_upload_mb=1)) as client:
        oversized = b"\x00" * (1024 * 1024 + 128)
        resp = client.post(
            "/api/v1/voices/clone",
            data={"name": "big_voice", "label": "Big", "language": "English"},
            files={"file": ("big.wav", oversized, "audio/wav")},
        )
        assert resp.status_code == 400
        assert "exceeds maximum" in resp.json()["detail"].lower()
