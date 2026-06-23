import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import config
from app.routers import voices
from app.services.asr_service import ASRService
from app.services.tts_service import TTSService

# Lifespan manager to load models at startup and release them at shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure storage folders exist
    os.makedirs(config.MODELS_DIR, exist_ok=True)
    os.makedirs(config.SAVED_VOICES_DIR, exist_ok=True)
    
    # Initialize and load ASR Service
    app.state.asr_service = ASRService()
    app.state.asr_service.load_model()
    
    # Initialize and load TTS Service
    app.state.tts_service = TTSService()
    app.state.tts_service.load_model()
    
    yield
    
    # Clean up state references on shutdown
    app.state.asr_service = None
    app.state.tts_service = None
    print("Servicios apagados de forma segura.")

# Initialize FastAPI
app = FastAPI(
    title="Qwen3-TTS Voice Cloning and ASR API",
    description="API modular para la transcripción y clonación de voces utilizando Qwen3-ASR y Qwen3-TTS.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for security
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(voices.router)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "description": "Qwen3 Voice API is running",
        "asr_model": config.ASR_MODEL_NAME,
        "tts_model": config.TTS_MODEL_NAME
    }
