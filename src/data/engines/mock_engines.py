"""Deterministic mock ASR/TTS engines for CI and fast local development."""

from __future__ import annotations

import hashlib
import io
import math
import struct
import wave
from pathlib import Path
from typing import Any


class MockASREngine:
    """Deterministic ASR engine that does not require torch or model downloads."""

    mode: str = "mock"

    def __init__(self, device: str = "cpu") -> None:
        self.device = device
        self._loaded = False

    def load_model(self) -> None:
        self._loaded = True

    def transcribe(self, audio_path: str, language: str | None = None) -> str:
        if not self._loaded:
            raise RuntimeError("MockASREngine is not loaded.")
        lang_label = language if language and language.lower() != "auto" else "auto"
        stem = Path(audio_path).stem or "sample"
        return f"[mock:{lang_label}] Reference transcript for {stem}."


class MockTTSEngine:
    """Deterministic TTS engine producing valid in-memory PCM 16-bit mono WAV bytes."""

    mode: str = "mock"

    def __init__(self, device: str = "cpu", sample_rate: int = 24000) -> None:
        self.device = device
        self.sample_rate = sample_rate
        self._loaded = False

    def load_model(self) -> None:
        self._loaded = True

    def extract_embedding(self, ref_audio_path: str, ref_text: str) -> dict[str, Any]:
        if not self._loaded:
            raise RuntimeError("MockTTSEngine is not loaded.")
        digest = hashlib.sha256(f"{Path(ref_audio_path).name}|{ref_text}".encode()).hexdigest()
        return {
            "mock": True,
            "digest": digest[:16],
            "ref_text": ref_text,
            "sample_rate": self.sample_rate,
        }

    def generate_audio(self, embedding: Any, text: str, language: str) -> bytes:
        if not self._loaded:
            raise RuntimeError("MockTTSEngine is not loaded.")
        if not text.strip():
            raise ValueError("Synthesis text must not be empty.")

        duration_s = min(max(len(text) * 0.04, 0.5), 3.0)
        num_frames = int(self.sample_rate * duration_s)
        seed_hex = embedding.get("digest", "a440") if isinstance(embedding, dict) else "a440"
        freq_hz = 220.0 + (int(seed_hex[:4], 16) % 220)
        amplitude = 10000

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)
            frames = bytearray()
            for i in range(num_frames):
                # Short linear fade-in/out to avoid clicks
                env = 1.0
                fade_len = min(240, num_frames // 4)
                if i < fade_len:
                    env = i / fade_len
                elif i > num_frames - fade_len:
                    env = (num_frames - i) / fade_len
                sample = int(
                    amplitude * env * math.sin(2.0 * math.pi * freq_hz * (i / self.sample_rate))
                )
                frames.extend(struct.pack("<h", sample))
            wav_file.writeframes(bytes(frames))
        return buffer.getvalue()
