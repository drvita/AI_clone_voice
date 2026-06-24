import os
import torch
from qwen_tts import Qwen3TTSModel
from huggingface_hub import snapshot_download
from app import config

class TTSService:
    def __init__(self):
        self.model = None
        self.device = os.getenv("DEVICE", "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model_path = os.path.join(config.MODELS_DIR, "Qwen3-TTS-1.7B-Base")

    def load_model(self):
        # Validate local directory and download if missing
        config_file = os.path.join(self.model_path, "config.json")
        if not os.path.exists(config_file):
            print(f"Modelo TTS no encontrado localmente. Descargando {config.TTS_MODEL_NAME} a {self.model_path}...")
            os.makedirs(self.model_path, exist_ok=True)
            snapshot_download(
                repo_id=config.TTS_MODEL_NAME,
                local_dir=self.model_path,
                ignore_patterns=["*.msgpack", "*.h5", "*.ot", "*.bin"]  # Ignore non-safetensors/unnecessary weights
            )
        
        # If running on CPU, disable device_map="auto" to prevent "meta tensors" distribution errors
        device_map_setting = "auto" if self.device in ["cuda", "mps"] else None

        print(f"Cargando modelo TTS desde {self.model_path} en el dispositivo: {self.device}...")
        self.model = Qwen3TTSModel.from_pretrained(
            self.model_path,
            device_map=device_map_setting,
            dtype=torch.bfloat16,
            attn_implementation=None,
        )
        if device_map_setting is None:
            self.model.model.to(self.device)
        print("¡Modelo TTS cargado exitosamente!")

    def clone_voice(self, ref_audio_path: str, ref_text: str, name: str) -> str:
        if not self.model:
            raise RuntimeError("TTSModel no está inicializado.")
        
        # Build prompt
        voice_clone_prompt = self.model.create_voice_clone_prompt(
            ref_audio=ref_audio_path,
            ref_text=ref_text
        )
        
        # Create output path
        os.makedirs(config.SAVED_VOICES_DIR, exist_ok=True)
        vox_path = os.path.join(config.SAVED_VOICES_DIR, f"{name}_voice.pt")
        
        # Save prompt to disk
        torch.save(voice_clone_prompt, vox_path)
        return vox_path

    def generate_speech(self, text: str, voice_clone_prompt, language: str = "English") -> bytes:
        import io
        import soundfile as sf
        
        if not self.model:
            raise RuntimeError("TTSModel no está inicializado.")
            
        print(f"Generando audio en idioma '{language}' para el texto: '{text[:50]}...'")
        wavs, fs = self.model.generate_voice_clone(
            text=text,
            voice_clone_prompt=voice_clone_prompt,
            language=language
        )
        
        buffer = io.BytesIO()
        sf.write(buffer, wavs[0], fs, format="WAV")
        buffer.seek(0)
        return buffer.read()
