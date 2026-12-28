"""Routes serving the static mobile-first Qwen3 Voice Cloning Studio UI."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

PROJECT_ROOT = Path(__file__).resolve().parents[3]
STATIC_DIR = PROJECT_ROOT / "static"

router = APIRouter(include_in_schema=False)


@router.get("/")
def serve_index() -> FileResponse:
    """Serve the studio single-page application."""
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html; charset=utf-8")
