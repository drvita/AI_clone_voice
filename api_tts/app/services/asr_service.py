import os
import torch
from typing import Optional
from qwen_asr import Qwen3ASRModel
from huggingface_hub import snapshot_download
from app import config

class ASRService:
    def __init__(self):
        self.model = None
        self.device = os.getenv("DEVICE", "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model_path = os.path.join(config.MODELS_DIR, "Qwen3-ASR-0.6B")

    def load_model(self):
        # Validate local directory and download if missing
        config_file = os.path.join(self.model_path, "config.json")
        if not os.path.exists(config_file):
            print(f"Modelo ASR no encontrado localmente. Descargando {config.ASR_MODEL_NAME} a {self.model_path}...")
            os.makedirs(self.model_path, exist_ok=True)
            snapshot_download(
                repo_id=config.ASR_MODEL_NAME,
                local_dir=self.model_path,
                ignore_patterns=["*.msgpack", "*.h5", "*.ot", "*.bin"]  # Ignore non-safetensors/unnecessary weights
            )
        
        # If running on CPU, disable device_map="auto" to prevent "meta tensors" distribution errors
        device_map_setting = "auto" if self.device in ["cuda", "mps"] else None

        print(f"Cargando modelo ASR desde {self.model_path} en el dispositivo: {self.device}...")
        self.model = Qwen3ASRModel.from_pretrained(
            self.model_path,
            device_map=device_map_setting,
            torch_dtype=torch.bfloat16,
        )
        if device_map_setting is None:
            self.model.model.to(self.device)
        print("¡Modelo ASR cargado exitosamente!")

    def transcribe(self, audio_path: str, language: Optional[str] = None) -> str:
        if not self.model:
            raise RuntimeError("ASRModel no está inicializado.")
        
        # If language is "auto" or not specified, we pass None to let the model auto-detect
        asr_lang = None if not language or language.lower() == "auto" else language
        
        results = self.model.transcribe(audio_path, language=asr_lang)
        if not results:
            return ""
        return results[0].text
