"""Audio normalization facade converting uploads into Qwen3-ready mono PCM WAV."""

from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from src.services.exceptions import ValidationError


class AudioNormalizerService:
    """Validates and normalizes reference audio to mono 16-bit PCM WAV."""

    def __init__(
        self,
        *,
        allowed_formats: list[str],
        max_upload_mb: int = 25,
        target_sample_rate: int = 24000,
    ) -> None:
        self.allowed_formats = {ext.lower().lstrip(".") for ext in allowed_formats}
        self.max_upload_bytes = max_upload_mb * 1024 * 1024
        self.target_sample_rate = target_sample_rate

    def validate_upload(self, filename: str, audio_bytes: bytes) -> str:
        """Validate non-empty payload, size limit, and allowed file extension."""
        if not audio_bytes:
            raise ValidationError("Audio file is empty.")
        if len(audio_bytes) > self.max_upload_bytes:
            max_mb = self.max_upload_bytes // (1024 * 1024)
            raise ValidationError(f"Audio file exceeds maximum allowed size of {max_mb} MB.")

        suffix = Path(filename or "").suffix.lower().lstrip(".")
        if not suffix or suffix not in self.allowed_formats:
            allowed = ", ".join(sorted(self.allowed_formats))
            raise ValidationError(
                f"Unsupported audio format '.{suffix or 'unknown'}'. Allowed: {allowed}."
            )
        return suffix

    def _try_normalize_with_soundfile(self, audio_bytes: bytes) -> bytes | None:
        """Decode WAV/FLAC/OGG via soundfile + stdlib PCM16 conversion if supported."""
        try:
            import soundfile as sf

            data, sample_rate = sf.read(io.BytesIO(audio_bytes), dtype="float32", always_2d=True)
        except Exception:
            return None

        # Mix down to mono
        mono = data.mean(axis=1)
        if mono.size == 0:
            raise ValidationError("Audio file contains no audio samples.")

        # Resample if needed using simple linear interpolation (no heavy librosa required)
        if sample_rate != self.target_sample_rate:
            target_len = max(1, int(round(mono.size * self.target_sample_rate / sample_rate)))
            import numpy as np

            src_idx = np.linspace(0.0, 1.0, num=mono.size, endpoint=True)
            dst_idx = np.linspace(0.0, 1.0, num=target_len, endpoint=True)
            mono = np.interp(dst_idx, src_idx, mono).astype("float32")

        # Normalize peak softly to avoid clipping
        peak = float(abs(mono).max()) if mono.size else 0.0
        if peak > 0.0:
            mono = (mono / peak) * 0.95

        import numpy as np

        pcm16 = (np.clip(mono, -1.0, 1.0) * 32767.0).astype("<i2")
        out_buf = io.BytesIO()
        with wave.open(out_buf, "wb") as wav_out:
            wav_out.setnchannels(1)
            wav_out.setsampwidth(2)
            wav_out.setframerate(self.target_sample_rate)
            wav_out.writeframes(pcm16.tobytes())
        return out_buf.getvalue()

    def _normalize_with_ffmpeg(self, suffix: str, audio_bytes: bytes) -> bytes:
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin is None:
            raise ValidationError(
                f"FFmpeg is required to decode '.{suffix}' audio files, but was not found on PATH."
            )

        with tempfile.TemporaryDirectory(prefix="vc_norm_") as tmp_dir:
            src_path = Path(tmp_dir) / f"input.{suffix}"
            dst_path = Path(tmp_dir) / "output.wav"
            src_path.write_bytes(audio_bytes)

            cmd = [
                ffmpeg_bin,
                "-y",
                "-i",
                str(src_path),
                "-ac",
                "1",
                "-ar",
                str(self.target_sample_rate),
                "-sample_fmt",
                "s16",
                "-f",
                "wav",
                str(dst_path),
            ]
            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    check=False,
                    timeout=30,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValidationError("Audio normalization timed out.") from exc

            if result.returncode != 0 or not dst_path.is_file():
                raise ValidationError(
                    f"Failed to decode '.{suffix}' audio file. Ensure the file is valid audio."
                )
            return dst_path.read_bytes()

    def normalize_to_qwen_wav(self, filename: str, audio_bytes: bytes) -> bytes:
        """Validate upload and convert to mono 16-bit PCM WAV bytes."""
        suffix = self.validate_upload(filename, audio_bytes)

        # For WAV/OGG try in-memory soundfile first; fallback to FFmpeg for compressed codecs.
        if suffix in {"wav", "ogg"}:
            normalized = self._try_normalize_with_soundfile(audio_bytes)
            if normalized is not None:
                return normalized

        return self._normalize_with_ffmpeg(suffix, audio_bytes)
