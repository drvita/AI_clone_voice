FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    sox \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir qwen-tts --no-deps



# Copy application source
COPY app ./app

# Expose port
EXPOSE 8000

# Set environment variables (directories will be mounted as volumes)
ENV MODELS_DIR=/app/models
ENV SAVED_VOICES_DIR=/app/saved_voices
ENV PYTHONUNBUFFERED=1

# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
