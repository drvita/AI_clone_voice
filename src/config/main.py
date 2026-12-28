"""FastAPI application factory, global error handlers, and lifespan manager."""

from __future__ import annotations

import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.config.dependencies import (
    build_audio_normalizer,
    build_engines,
    build_storage_backend,
    build_voice_repository,
)
from src.config.settings import Settings
from src.presentation.api import health, synthesis, voices
from src.presentation.web import routes as web_routes
from src.services.exceptions import ConflictError, NotFoundError, ValidationError
from src.services.speech_synthesis import SpeechSynthesisService
from src.services.voice_cloning import VoiceCloningService


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s level=%(levelname)s logger=%(name)s msg=%(message)s",
        stream=sys.stdout,
        force=True,
    )


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ValidationError)
    async def handle_validation_error(_: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @app.exception_handler(NotFoundError)
    async def handle_not_found_error(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(ConflictError)
    async def handle_conflict_error(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    app_settings = settings or Settings()
    logger = logging.getLogger("voice_cloning")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        storage = build_storage_backend(app_settings)
        voice_repository = build_voice_repository(storage, app_settings)
        asr_engine, tts_engine = build_engines(app_settings)
        normalizer = build_audio_normalizer(app_settings)

        asr_engine.load_model()
        tts_engine.load_model()

        app.state.settings = app_settings
        app.state.storage = storage
        app.state.voice_repository = voice_repository
        app.state.asr_engine = asr_engine
        app.state.tts_engine = tts_engine
        app.state.voice_cloning_service = VoiceCloningService(
            storage=storage,
            repository=voice_repository,
            asr_engine=asr_engine,
            tts_engine=tts_engine,
            normalizer=normalizer,
            supported_languages=app_settings.languages_list,
        )
        app.state.speech_synthesis_service = SpeechSynthesisService(
            storage=storage,
            repository=voice_repository,
            tts_engine=tts_engine,
            supported_languages=app_settings.languages_list,
        )

        logger.info(
            "Startup complete mode=%s device=%s storage_ok=%s",
            asr_engine.mode,
            asr_engine.device,
            storage.is_accessible(),
        )
        yield
        app.state.asr_engine = None
        app.state.tts_engine = None
        logger.info("Shutdown complete")

    app = FastAPI(
        title="Qwen3 Voice Cloning Studio",
        description="Local-first voice cloning and TTS monolith using Qwen3.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    _register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(voices.router)
    app.include_router(synthesis.router)
    if web_routes.STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(web_routes.STATIC_DIR)), name="static")
    app.include_router(web_routes.router)
    return app


app = create_app()
