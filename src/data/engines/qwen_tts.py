"""Real Qwen3 TTS engine with lazy ML imports and automatic device selection."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from src.data.engines.qwen_asr import detect_torch_device


class QwenTTSEngine:
    """Wrapper around Qwen3TTSModel with lazy dependency loading."""

    mode: str = "real"

    def __init__(self, model_name: str, models_dir: str | Path) -> None:
        self.model_name = model_name
        self.models_dir = Path(models_dir).resolve()
        self.model_path = self.models_dir / model_name.split("/")[-1]
        self.device = "cpu"
        self.model = None

    def load_model(self) -> None:
        import torch
        from huggingface_hub import snapshot_download
        from qwen_tts import Qwen3TTSModel

        self.device = detect_torch_device()
        config_file = self.model_path / "config.json"
        if not config_file.exists():
            self.model_path.mkdir(parents=True, exist_ok=True)
            snapshot_download(
                repo_id=self.model_name,
                local_dir=str(self.model_path),
                ignore_patterns=["*.msgpack", "*.h5", "*.ot", "*.bin"],
            )

        device_map = "auto" if self.device in {"cuda", "mps"} else None
        self.model = Qwen3TTSModel.from_pretrained(
            str(self.model_path),
            device_map=device_map,
            dtype=torch.bfloat16,
            attn_implementation=None,
        )
        if device_map is None:
            self.model.model.to(self.device)

    def extract_embedding(self, ref_audio_path: str, ref_text: str) -> Any:
        if self.model is None:
            raise RuntimeError("QwenTTSEngine is not loaded.")
        return self.model.create_voice_clone_prompt(
            ref_audio=ref_audio_path,
            ref_text=ref_text,
        )

    def generate_audio(self, embedding: Any, text: str, language: str) -> bytes:
        import soundfile as sf

        if self.model is None:
            raise RuntimeError("QwenTTSEngine is not loaded.")
        wavs, sample_rate = self.model.generate_voice_clone(
            text=text,
            voice_clone_prompt=embedding,
            language=language,
        )
        buffer = io.BytesIO()
        sf.write(buffer, wavs[0], sample_rate, format="WAV")
        return buffer.getvalue()
