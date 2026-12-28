"""Real Qwen3 ASR engine with lazy ML imports and automatic device selection."""

from __future__ import annotations

import os
from pathlib import Path


def detect_torch_device() -> str:
    """Detect optimal inference device (mps / cuda / cpu) with DEVICE env override."""
    override = os.getenv("DEVICE")
    if override:
        return override
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


class QwenASREngine:
    """Wrapper around Qwen3ASRModel with lazy dependency loading."""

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
        from qwen_asr import Qwen3ASRModel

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
        self.model = Qwen3ASRModel.from_pretrained(
            str(self.model_path),
            device_map=device_map,
            torch_dtype=torch.bfloat16,
        )
        if device_map is None:
            self.model.model.to(self.device)

    def transcribe(self, audio_path: str, language: str | None = None) -> str:
        if self.model is None:
            raise RuntimeError("QwenASREngine is not loaded.")
        asr_lang = None if not language or language.lower() == "auto" else language
        results = self.model.transcribe(audio_path, language=asr_lang)
        if not results:
            return ""
        return results[0].text
