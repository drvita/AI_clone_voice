# Harness Protocol — Qwen3 Voice Cloning Studio

Este repositorio opera bajo el protocolo de **Fábrica de Desarrollo Agéntica**.

## 1. Lectura de Arquitectura y Navegación de Memoria
1. Lee primero [ARCHITECTURE.md](../../ARCHITECTURE.md) como fuente de verdad arquitectónica (Monolito Modular en **3 Capas estrictas**).
2. Consulta `02-docs/INDEX.md` (ignorado en Git) y abre únicamente los nodos necesarios para la tarea.

## 2. Triage Inicial
- **Tarea Sencilla** (1–2 archivos, sin cambios de contratos, capas, seguridad de archivos ni UI): ejecución directa + validación técnica.
- **Tarea Compleja** (múltiples archivos/capas, motores ML, storage/normalización de audio o UI): activa `.agents/skills/architecture-reviewer/SKILL.md`.

## 3. Ciclo para Tareas Complejas
1. **Spec:** Crear o abrir `02-docs/specs/SPEC-XXX-slug/spec.md`.
2. **Builder:** Implementar cambios respetando `presentation -> services -> data` y ejecutar validaciones con `MOCK_MODELS=true`.
3. **Revisores Independientes:**
   - Subagente `research` (solo lectura): audita seguridad (anti-*path traversal*, validación de audio, XSS) y fronteras de 3 Capas.
   - Subagente `browser`: valida UX/UI en móvil (`390x844`) y desktop (`1280x800`) cuando haya cambios en `static/`.
4. **Evaluador (máx. 3 intentos):**
   - Si aprueba sin errores: verificar `git status --short` (excluyendo `02-docs/`, `.env`, `models/`, `saved_voices/`, `generated_audio/`, `storage/`), crear un **Conventional Commit** atómico con los archivos del SPEC y registrar el hash en `evaluacion.md`.
   - Si falla en el 3.er intento: detener y escalar al Ingeniero sin hacer commit.
