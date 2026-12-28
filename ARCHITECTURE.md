# ARCHITECTURE.md — Qwen3 Voice Cloning Studio

> Arquitectura del monolito modular **Qwen3 Voice Cloning Studio** (licencia Apache 2.0, uso comercial permitido).
> Este repositorio demuestra **Arquitectura de 3 Capas estrictas** (`Presentation → Services → Data & Model Engines`) aplicada a un servicio de inferencia ML local.

---

## 1. Definición del Problema y Restricciones

### Problema de negocio
Se necesita una aplicación local, rápida de levantar y fácil de evaluar que demuestre cómo funciona **Qwen3** (`Qwen3-ASR-0.6B` y `Qwen3-TTS-12Hz-1.7B-Base`) en clonación *zero-shot* de voces y síntesis de texto a voz (TTS), ofreciendo dos flujos claros sin fricción de cuentas ni servicios en la nube:
1. **Clonar voces:** subir o grabar audio en distintos formatos, etiquetarlo, normalizarlo al formato WAV mono ideal para Qwen3, transcribirlo con ASR y guardar su embedding.
2. **Sintetizar y compartir:** seleccionar una voz clonada, escribir texto en el idioma deseado, escuchar el audio generado, descargarlo (`.wav`) o compartirlo mediante enlace.

### Actores y casos de uso críticos
| Actor | Interacción | Casos de uso críticos |
| :--- | :--- | :--- |
| **Usuario / Evaluador Local** | Navegador (`GET /`) | 1. Subir/grabar audio en `.mp3/.wav/.m4a/.ogg/.webm`, etiquetarlo y clonarlo. 2. Listar y eliminar voces guardadas. 3. Sintetizar texto con una voz clonada, reproducir, descargar y compartir el resultado. |
| **Desarrollador / CI** | Terminal (`venv`) | 4. Ejecutar tests y probar la UI al instante con `MOCK_MODELS=true` sin descargar ~4 GB de pesos. |

### Restricciones reales
- **Ejecución local-first:** Inferencia en hardware propio (Apple Silicon MPS, CUDA o CPU) usando `venv` con Python 3.11+ para aprovechar aceleración nativa.
- **Un solo monolito:** Se eliminan `frontend/` (Next.js separado), `live/` (CLI de audio en vivo) y `Tutorial.ipynb`; FastAPI sirve tanto la API REST como la UI ligera mobile-first (`static/`).
- **Sin autenticación:** Aplicación demostrativa local sin login de usuarios.
- **Pruebas ligeras:** Modo `MOCK_MODELS=true` obligatorio para CI y pruebas rápidas sin modelos reales.
- **Licencia permisiva comercial:** Apache 2.0 (incluye concesión explícita de patentes).

---

## 2. Principios Rectores y *Trade-offs*

| Prioridad | Atributo de Calidad | Cómo se materializa | *Trade-off* aceptado |
| :--- | :--- | :--- | :--- |
| 1 | **Privacidad (Local-First)** | Todo el procesamiento ASR/TTS y almacenamiento ocurre en la máquina local sin APIs externas. | Requiere hardware local para inferencia real (`MOCK_MODELS=true` para pruebas rápidas). |
| 2 | **Simplicidad en 3 Capas** | Separación estricta `Presentation → Services → Data & Engines` sin capas ceremoniales innecesarias. | No se usa Arquitectura Hexagonal completa porque un servicio de inferencia ML no necesita múltiples puertos inbound. |
| 3 | **Seguridad en archivos** | Sanitización estricta de nombres de voz, validación de formato/tamaño y prevención de *path traversal* en `StorageBackend`. | Solo se permiten nombres alfanuméricos normalizados para identificar voces. |
| 4 | **Reproducibilidad** | Motores ASR/TTS y storage abstraídos con `Protocol` para intercambiar implementaciones reales y mocks. | Ligera indirección mediante inyección de dependencias en FastAPI (`Depends()`). |

---

## 3. Estilo Arquitectónico (Macro e Interno)

- **Nivel Macro — Monolito Modular (servicio único):**
  FastAPI sirve la API REST (`/api/v1/*`) y la interfaz web mobile-first (`static/` en `/`). Se arranca con un único comando en `venv` (`uvicorn src.config.main:app --reload`).
  *Alternativas descartadas:*
  - Microservicios (`api_tts` + `frontend` Next.js separado): introduce build step de Node, proxy BFF extra y doble proceso sin necesitar SSR ni login.
  - CLI `live/` en tiempo real: requiere drivers virtuales de audio del SO (BlackHole/VB-Cable) y Qwen3-TTS 1.7B no ofrece latencia sub-200 ms.

- **Nivel Interno — Arquitectura de 3 Capas Estrictas:**
  1. **`src/presentation/`** *(Capa de Presentación):* Routers FastAPI, DTOs Pydantic, manejo global de errores y rutas para servir la UI estática. **Nunca** accede a disco ni a PyTorch directamente.
  2. **`src/services/`** *(Capa de Negocio):* `AudioNormalizerService`, `VoiceCloningService`, `SpeechSynthesisService`. **Nunca** importa FastAPI (`Request`, `UploadFile`, `HTTPException`).
  3. **`src/data/`** *(Capa de Datos y Motores ML):* `VoiceRepository`, `LocalStorageBackend`, `QwenASREngine`, `QwenTTSEngine`, `MockASREngine`, `MockTTSEngine`.

---

## 4. Stack, Paradigma, SOLID y Patrones

- **Stack:** Python 3.11+, FastAPI, PyTorch / Torchaudio, `qwen-asr`, `librosa` / `soundfile` (o FFmpeg) para normalización de audio, y UI estática HTML5 + CSS moderno + JS vanilla (con Web Share API y descarga `.wav`).
- **Paradigma:** POO guiada por contratos ligeros (`typing.Protocol` para `ASREngine`, `TTSEngine`, `StorageBackend` y `VoiceRepository`).
- **SOLID aterrizado:**
  - **S:** Normalización de audio, clonación, síntesis y persistencia viven en clases/módulos separados.
  - **O / L:** `MockASREngine` y `MockTTSEngine` sustituyen a Qwen3 de forma transparente cuando `MOCK_MODELS=true`.
  - **I:** Contratos pequeños y enfocados (`ASREngine` vs `TTSEngine` vs `StorageBackend`).
  - **D:** `src/config/dependencies.py` inyecta las instancias en los routers vía `Depends()`.
- **Patrones de datos y versionado:**
  - `Repository` de embeddings (`.pt`) + índice `metadata.json` versionado con campo `schema_version` y migrador reversible (*Expand & Contract*) sin BD relacional pesada.
  - `DTO / Schema Boundary` (Pydantic v2 en `presentation/schemas/`).
  - `Storage Abstraction` (disco local hoy, intercambiable por S3/R2).
- **Patrones de aplicación:** `Dependency Injection`, `Strategy` (dispositivo `mps`/`cuda`/`cpu` y modo `real`/`mock`) y `Facade` (`AudioNormalizerService`).

---

## 5. Calidad Evolutiva (Fitness Functions) y Cloud-Ready (12-Factor)

### Fitness Functions automatizables
- **Fronteras de 3 Capas (`import-linter`):**
  - `src.presentation` → `src.services` → `src.data` (se prohíbe que `presentation` importe `data` directamente).
  - `src.services` no puede importar `fastapi` ni `starlette`.
- **Acoplamiento circular:** `cycles = 0`.
- **Métricas `A / I / D` (Robert C. Martin):** `D <= 0.30` en `src/services/`, alerta si `D > 0.50`.
- **Calidad y pruebas:** `ruff check src tests` y `MOCK_MODELS=true pytest` sin descargar modelos pesados.

### Preparación Cloud-Ready (12-Factor)
- Almacenamiento abstraído detrás de `StorageBackend` (local hoy → S3/R2 mañana).
- Configuración 100% por variables de entorno (`.env.example`).
- Logs estructurados a `stdout`.
- `GET /api/health` reportando estado real de motores (`real` | `mock`), dispositivo (`mps` | `cuda` | `cpu`) y accesibilidad de storage.

---

## 6. Diagramas C4 y Secuencia (Mermaid)

### C4 Nivel 1 — Diagrama de Contexto
```mermaid
flowchart TB
    User["Usuario / Evaluador Local"]
    System["Qwen3 Voice Cloning Studio (Monolito)"]
    HF["Hugging Face Hub (descarga inicial de pesos Qwen3)"]

    User -->|"Sube/graba audios, clona, sintetiza, descarga y comparte"| System
    System -.->|"Solo primera ejecucion en modo real"| HF
```

### C4 Nivel 2 — Diagrama de Contenedores
```mermaid
flowchart TB
    subgraph Mono["voice-cloning/ (Servicio unico FastAPI)"]
        WebUI["UI Estática Mobile-First (static/)"]
        API["API REST + 3 Capas (src/)"]
    end

    Storage["Storage Local (models/, saved_voices/, generated_audio/, temp/)"]
    Engines["Motores ASR/TTS (Qwen3 real o Mock)"]

    WebUI -->|"fetch /api/v1/*"| API
    API -->|"StorageBackend"| Storage
    API -->|"ASREngine / TTSEngine"| Engines
```

### C4 Nivel 3 — Arquitectura Interna de 3 Capas
```mermaid
flowchart TB
    subgraph P["Capa 1: src/presentation"]
        Routers["API Routers (/api/v1/voices, /synthesis, /health)"]
        Schemas["DTOs Pydantic"]
        Web["Web Routes (GET / y estaticos)"]
    end

    subgraph S["Capa 2: src/services"]
        Norm["AudioNormalizerService"]
        Clone["VoiceCloningService"]
        Synth["SpeechSynthesisService"]
    end

    subgraph D["Capa 3: src/data"]
        Repo["VoiceRepository (.pt + metadata.json)"]
        Store["LocalStorageBackend"]
        ASR["QwenASREngine / MockASREngine"]
        TTS["QwenTTSEngine / MockTTSEngine"]
    end

    Routers --> Schemas
    Routers --> Clone
    Routers --> Synth
    Clone --> Norm
    Clone --> ASR
    Clone --> TTS
    Clone --> Repo
    Synth --> Repo
    Synth --> TTS
    Synth --> Store
```

### Secuencia 1 — Flujo de Clonación de Voz
```mermaid
sequenceDiagram
    actor U as Usuario
    participant UI as Web UI (/)
    participant P as Presentation (/api/v1/voices/clone)
    participant N as AudioNormalizerService
    participant C as VoiceCloningService
    participant E as ASR + TTS Engines
    participant R as VoiceRepository

    U->>UI: Sube/graba audio + etiqueta + idioma
    UI->>P: POST multipart/form-data
    P->>P: Valida formato, tamano y nombre seguro
    P->>C: clone_voice(name, audio_bytes, language)
    C->>N: normalize_to_qwen_wav(audio_bytes)
    N-->>C: WAV mono PCM normalizado
    C->>E: transcribe(wav_path, language)
    E-->>C: Texto transcrito
    C->>E: extract_embedding(wav_path, text)
    E-->>C: Embedding de voz (.pt)
    C->>R: save_voice(name, embedding, metadata)
    R-->>C: Registro persistido
    C-->>P: VoiceDTO
    P-->>UI: 201 Created + metadata
```

### Secuencia 2 — Flujo de Síntesis, Descarga y Compartir
```mermaid
sequenceDiagram
    actor U as Usuario
    participant UI as Web UI (/)
    participant P as Presentation (/api/v1/synthesis)
    participant S as SpeechSynthesisService
    participant R as VoiceRepository
    participant TTS as TTSEngine
    participant ST as StorageBackend

    U->>UI: Elige voz + texto + idioma
    UI->>P: POST /api/v1/synthesis
    P->>S: synthesize(voice_name, text, language)
    S->>R: get_voice(voice_name)
    R-->>S: Embedding + metadata
    S->>TTS: generate_audio(embedding, text, language)
    TTS-->>S: Audio WAV generado
    S->>ST: save_generated_audio(id, wav_bytes)
    ST-->>S: Audio guardado
    S-->>P: SynthesisDTO (audio_url, download_url)
    P-->>UI: 200 OK
    U->>UI: Reproduce, descarga (.wav) o comparte enlace
```

---

## 7. Siguientes Pasos (Cadena de Skills)

1. **`software-factory-harness`**: Configurado en `./AGENTS.md`, `./.agents/` y memoria local `./02-docs/` (ignorada en Git).
2. **`changelog-generator`**: Usar al cerrar `SPEC-004` para documentar la versión bajo Keep a Changelog 1.1.0.
