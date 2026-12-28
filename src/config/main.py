"""FastAPI application factory and lifespan manager."""

from __future__ import annotations

import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.dependencies import build_engines, build_storage_backend, build_voice_repository
from src.config.settings import Settings
from src.presentation.api import health


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s level=%(levelname)s logger=%(name)s msg=%(message)s",
        stream=sys.stdout,
        force=True,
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

        asr_engine.load_model()
        tts_engine.load_model()

        app.state.settings = app_settings
        app.state.storage = storage
        app.state.voice_repository = voice_repository
        app.state.asr_engine = asr_engine
        app.state.tts_engine = tts_engine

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

    app.include_router(health.router)
    return app


app = create_app()
