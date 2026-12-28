FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY static ./static

ENV PYTHONUNBUFFERED=1 \
    MOCK_MODELS=true \
    MODELS_DIR=/app/models \
    STORAGE_DIR=/app/storage \
    SAVED_VOICES_DIR=/app/saved_voices \
    GENERATED_AUDIO_DIR=/app/generated_audio

EXPOSE 8000

CMD ["uvicorn", "src.config.main:app", "--host", "0.0.0.0", "--port", "8000"]
