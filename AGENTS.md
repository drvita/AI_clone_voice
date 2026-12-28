# AGENTS.md — Qwen3 Voice Cloning Studio

- Dirígete al usuario como **Ingeniero**.
- Apégate a buenas prácticas de ingeniería salvo indicación explícita en contrario.

## Fuente de Verdad y Protocolo
- Arquitectura de 3 Capas del monolito: [ARCHITECTURE.md](ARCHITECTURE.md)
- Protocolo de trabajo y triage: [.agents/rules/harness-protocol.md](.agents/rules/harness-protocol.md)
- Memoria operativa (ignorada en Git): `02-docs/INDEX.md`

## Entornos de Ejecución
- **Desarrollo rápido con mocks (sin descargar modelos de ~4 GB):**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  MOCK_MODELS=true uvicorn src.config.main:app --reload --port 8000
  ```
- **Modo real (aceleración MPS/CUDA/CPU):** `MOCK_MODELS=false uvicorn src.config.main:app --port 8000`.

## Reglas Clave del Proyecto
- **Arquitectura de 3 Capas estrictas:** `src/presentation` → `src/services` → `src/data` (prohibido `presentation -> data` y prohibido `services -> fastapi`).
- Sanitizar siempre nombres de voz y rutas (prevención estricta de *path traversal*).
- Nunca subas `02-docs/`, `.env`, `models/`, `saved_voices/`, `generated_audio/` ni `storage/` al repositorio.
