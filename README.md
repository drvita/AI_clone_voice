# Qwen3 Voice Cloning Studio

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-0F766E.svg)](LICENSE)

Local-first **voice cloning and text-to-speech (TTS)** modular monolith built with **FastAPI**, **Qwen3** (`Qwen3-ASR-0.6B` and `Qwen3-TTS-12Hz-1.7B-Base`), and a lightweight mobile-first web UI.

## Use Cases & Highlights

- **Private Local-First Audio:** Clone custom voices and synthesize speech without sending voice samples to third-party cloud APIs.
- **Instant Zero-GPU Evaluation:** Ships with `MOCK_MODELS=true` mode to test the full UI, REST API, and WAV pipeline without downloading ~4 GB of weights.
- **Production-Grade Modularity:** Strict 3-tier boundaries enforced automatically by `import-linter`, anti-path-traversal storage guards, and versioned metadata schemas.

## Architecture (3-Tier Modular Monolith)

See [ARCHITECTURE.md](./ARCHITECTURE.md) for full C4 diagrams, sequence flows, and trade-offs.

```text
src/presentation/  →  src/services/  →  src/data/
   (FastAPI, DTOs,       (AudioNormalizer,   (VoiceRepository,
    Static Web UI)        VoiceCloning,       LocalStorageBackend,
                          SpeechSynthesis)    Qwen3 / Mock Engines)
```

- **`src/presentation/`** serves the REST API (`/api/v1/*`) and static mobile-first UI (`static/`). Never accesses disk or PyTorch directly.
- **`src/services/`** contains framework-agnostic business logic (zero `fastapi`/`starlette` imports).
- **`src/data/`** encapsulates `Protocol`-based storage (`LocalStorageBackend` with strict anti-path traversal), versioned `VoiceRepository` (`metadata.json` with `schema_version: 1`), and real/mock ASR & TTS engines.
- **`src/config/`** acts as the composition root (12-Factor `Settings` and FastAPI `Depends()` wiring).

## Quickstart in 60s (Mock Mode)

Test the entire studio immediately **without downloading ~4 GB of model weights**:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
MOCK_MODELS=true uvicorn src.config.main:app --reload --port 8000
```

Open `http://localhost:8000` to clone voices (upload or record) and synthesize WAV audio.

### Real Inference Mode (MPS / CUDA / CPU)

```bash
pip install -r requirements-ml.txt
MOCK_MODELS=false uvicorn src.config.main:app --port 8000
```

Weights download automatically from Hugging Face Hub on first run into `MODELS_DIR`.

## Optional Docker Run

```bash
docker compose up --build
```

For real GPU/ML inference inside Docker, install `requirements-ml.txt` in the image and set `MOCK_MODELS=false`.

## API Examples

Check engine status:

```bash
curl -s http://localhost:8000/api/health
```

Clone a voice (`studio_narrator`):

```bash
curl -s -X POST http://localhost:8000/api/v1/voices/clone \
  -F "name=studio_narrator" \
  -F "label=Studio Narrator" \
  -F "language=English" \
  -F "file=@sample.wav"
```

Synthesize speech (`studio_narrator`):

```bash
curl -s -X POST http://localhost:8000/api/v1/synthesis \
  -H "Content-Type: application/json" \
  -d '{"voice_name":"studio_narrator","text":"Welcome to Qwen3 Voice Studio.","language":"English"}'
```

Download the generated audio using the returned `download_url`:

```bash
curl -L -o output.wav "http://localhost:8000/api/v1/synthesis/<audio_id>/audio?download=1"
```

## Fitness Functions & Tests

```bash
ruff check src tests
lint-imports
MOCK_MODELS=true pytest -v
```

- `lint-imports` enforces 3-tier boundaries (`presentation → services → data`, zero `fastapi` in `services`, zero direct `data` imports in `presentation`).
- `MOCK_MODELS=true pytest` verifies path-traversal rejection, `metadata.json` migration reversibility, deterministic mock WAV generation, REST API contracts, and static UI security (zero `innerHTML`, zero CSS gradients).

## License

[Apache License 2.0](./LICENSE)
