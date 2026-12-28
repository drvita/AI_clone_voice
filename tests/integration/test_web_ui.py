"""Integration checks for SPEC-003 mobile-first web UI and static assets."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from src.config.main import create_app
from src.config.settings import Settings


def test_web_ui_served_with_safe_static_assets(tmp_path: Path) -> None:
    settings = Settings(
        mock_models=True,
        storage_dir=tmp_path / "storage",
        saved_voices_dir=tmp_path / "saved_voices",
        generated_audio_dir=tmp_path / "generated_audio",
        models_dir=tmp_path / "models",
    )
    with TestClient(create_app(settings)) as client:
        index_resp = client.get("/")
        assert index_resp.status_code == 200
        assert "text/html" in index_resp.headers["content-type"]
        assert "Qwen3 Voice Studio" in index_resp.text
        assert "/static/css/styles.css" in index_resp.text
        assert "/static/js/app.js" in index_resp.text

        css_resp = client.get("/static/css/styles.css")
        assert css_resp.status_code == 200
        assert "#111214" in css_resp.text
        assert "#EA580C" in css_resp.text
        css_lower = css_resp.text.lower()
        assert "linear-gradient" not in css_lower
        assert "radial-gradient" not in css_lower
        assert "conic-gradient" not in css_lower

        js_resp = client.get("/static/js/app.js")
        assert js_resp.status_code == 200
        assert "innerHTML" not in js_resp.text
        assert "outerHTML" not in js_resp.text
        assert "insertAdjacentHTML" not in js_resp.text
