import os
from typing import List

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, os.getenv("MODELS_DIR", "models"))
SAVED_VOICES_DIR = os.path.join(BASE_DIR, os.getenv("SAVED_VOICES_DIR", "saved_voices"))

# Model Names/Repos
ASR_MODEL_NAME = os.getenv("ASR_MODEL_NAME", "Qwen/Qwen3-ASR-0.6B")
TTS_MODEL_NAME = os.getenv("TTS_MODEL_NAME", "Qwen/Qwen3-TTS-12Hz-1.7B-Base")

# Audio Formats
SUPPORTED_AUDIO_FORMATS = os.getenv("SUPPORTED_AUDIO_FORMATS", "mp3,wav,m4a,ogg,webm").split(",")

# Security
ALLOWED_CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_CORS_ORIGINS",
        "http://localhost:3000,http://localhost:8000"
    ).split(",")
]

# Supported Languages (Centralized)
SUPPORTED_LANGUAGES = ["Spanish", "English", "French", "Portuguese", "Italian"]

