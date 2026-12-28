---
name: architecture-reviewer
description: >-
  Orquesta el ciclo Spec -> Builder -> Revisores -> Evaluador (max 3 intentos)
  con commit atomico por SPEC aprobado para voice-cloning (3 Capas).
---

# Architecture Reviewer — Qwen3 Voice Cloning Studio

## Paso 0: Contexto y Triage
1. Lee `ARCHITECTURE.md` y `02-docs/INDEX.md`.
2. Confirma que la tarea requiere revisión completa (capas, storage, normalización audio, motores ML o UI).

## Paso 1: Especificación
Usa o crea `02-docs/specs/SPEC-XXX-slug/` desde `02-docs/specs/_TEMPLATE/`.

## Paso 2: Builder y Validación Técnica
```bash
ruff check src tests
lint-imports
MOCK_MODELS=true pytest
curl -sf http://localhost:8000/api/health
```

## Paso 3: Revisores Independientes
- **`research` (Seguridad y Arquitectura):**
  - Cumple `src.presentation -> src.services -> src.data` (sin saltos ni `fastapi` en `services/`).
  - Sanitización contra *path traversal* en `StorageBackend` y `VoiceRepository`.
  - Validación de tamaño/formato en subida de audio y cero `innerHTML` sin sanitizar en `static/`.
  - Registra dictamen en `review-seguridad.md`.
- **`browser` (UX/UI):** Si hubo cambios en `static/`, valida los 2 flujos (Clonar / Sintetizar + Descargar/Compartir) en `390x844` y `1280x800` con `MOCK_MODELS=true`, y registra en `review-ux-ui.md`.

## Paso 4: Evaluador (máx. 3 intentos)
Actualiza `evaluacion.md` comparando evidencia contra `spec.md`.
- Si todo pasa sin errores:
  1. Verifica `git status --short` para confirmar que `02-docs/`, `.env`, `models/`, `saved_voices/`, `generated_audio/` y `storage/` no están en staging.
  2. Crea un Conventional Commit atómico solo con los archivos del SPEC:
     ```bash
     git add <archivos-del-spec> && git commit -m "<tipo>(voice-cloning): <resumen> (SPEC-XXX)"
     ```
  3. Registra el hash en `evaluacion.md`, marca `APROBADO` y actualiza `02-docs/servicios/voice-cloning.md` y `02-docs/INDEX.md`.
- Si falla y el intento es `< 3`: devolver al Builder (sin commit).
- Si falla en el intento `3`: marcar `REQUIERE_INTERVENCION_HUMANA` y escalar al Ingeniero (sin commit).
