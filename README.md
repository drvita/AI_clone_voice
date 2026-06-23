# Qwen3-TTS & Qwen3-ASR Voice Cloning Service (Microservicios)

Este proyecto proporciona una arquitectura de microservicios compuesta por una API modular utilizando **FastAPI** para la transcripción automática de audio (ASR) y la clonación instantánea de voces utilizando los modelos oficiales **Qwen3-ASR-0.6B** y **Qwen3-TTS-12Hz-1.7B-Base**, y un frontend responsivo y estético desarrollado en **Next.js**.

La comunicación entre el cliente (navegador) y la API de Python se realiza de manera segura mediante **Route Handlers** (servidores proxy del lado del servidor) en Next.js, protegiendo las peticiones directas al backend.

---

## Estructura del Proyecto

```text
Qwen3_TTS/
├── api_tts/                # Microservicio de Backend (Python/FastAPI)
│   ├── app/                # Código fuente de FastAPI
│   │   ├── config.py       # Configuración dinámica
│   │   ├── main.py         # Inicialización y ciclo de vida de modelos
│   │   ├── routers/        # Rutas de endpoints (/voices)
│   │   └── services/       # Lógica del modelo (ASR y TTS)
│   ├── models/             # Pesos de los modelos Qwen3 (ignorado por Git)
│   ├── saved_voices/       # Embeddings de voces clonadas (.pt) (ignorado por Git)
│   ├── requirements.txt    # Dependencias de producción
│   └── Tutorial.ipynb      # Notebook con tutorial y pruebas
├── frontend/               # Microservicio de Frontend (Next.js/React)
│   ├── src/                # Código fuente de Next.js (App Router)
│   └── package.json        # Dependencias de Node
├── README.md               # Documentación principal
└── .gitignore              # Configuración de exclusiones Git
```

---

## Ejecución Local

Para levantar el proyecto en su máquina local de forma nativa, siga los siguientes pasos:

### 1. Iniciar el Backend (`api_tts/`)

Asegúrese de tener instalado Python 3.11 en su sistema.

#### Instalar dependencias:
```bash
cd api_tts
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Ejecutar el servidor uvicorn:
El backend se ejecutará por defecto en `http://localhost:8000`.
```bash
./.venv/bin/uvicorn app.main:app --port 8000 --reload
```

---

### 2. Iniciar el Frontend (`frontend/`)

El frontend de Next.js se conectará automáticamente a `http://localhost:8000` para realizar las operaciones del proxy.

#### Instalar dependencias de Node:
```bash
cd frontend
npm install
```

#### Ejecutar el servidor de desarrollo:
El frontend se levantará en `http://localhost:3000`.
```bash
npm run dev
```

Abra su navegador en [http://localhost:3000](http://localhost:3000) para interactuar con la aplicación.

---

## Arquitectura de Red y Seguridad (Route Handlers)

El frontend de Next.js actúa como proxy seguro para evitar exponer directamente los puertos del backend a internet:
- **`GET /api/voices`**: Obtiene el listado de voces desde `http://localhost:8000/voices`.
- **`POST /api/voices?name=...`**: Reenvía los datos de audio multipart para la clonación a `POST http://localhost:8000/voices/clone`.
- **`DELETE /api/voices/[name]`**: Solicita la eliminación de una voz a `DELETE http://localhost:8000/voices/[name]`.
- **`POST /api/voices/tts`**: Envía el texto o audio de entrada, recibe el flujo de audio sintetizado (`WAV`) del backend y lo sirve de vuelta al navegador.

---

## API Referencia (FastAPI - Backend Directo)

### 1. Estado de la API
* **Endpoint:** `GET /`
* **Descripción:** Comprueba el estado de la API.

### 2. Clonar Voz desde Referencia
* **Endpoint:** `POST /voices/clone`
* **Parámetros Query:** 
  * `name` (str): Nombre identificador único para la voz clonada (ej. `beto_carnal`).
* **Form-data (File):**
  * `file`: Archivo de audio de referencia (`.mp3`, `.wav`, `.m4a`, `.ogg`, o `.webm`).
* **Respuesta de Éxito (`HTTP 200`):**
  ```json
  {
      "success": true,
      "message": "Clonación completada y guardada con éxito.",
      "name": "beto_carnal",
      "transcription": "Texto transcrito del audio de referencia..."
  }
  ```

### 3. Síntesis de Voz y TTS
* **Endpoint:** `POST /voices/tts`
* **Form-data:**
  * `name` (str): Identificador base de la voz clonada a cargar (ej. `beto_carnal`).
  * `text` (str, opcional): Texto a sintetizar.
  * `file` (file, opcional): Archivo de audio de entrada a transcribir y sintetizar.
* **Respuesta:** Archivo de audio de salida (`audio/wav`) que contiene la voz sintetizada.

---

## Cambiador de Voz en Vivo en Terminal (CLI)

El script interactivo en `live/voice_changer.py` permite capturar audio de su micrófono en tiempo real, detectar cuando termina de hablar utilizando un algoritmo de **Detección de Actividad de Voz (VAD)** basado en energía, enviar el segmento a la API para su transformación, y reproducir el resultado a través de un canal virtual de audio loopback (como **BlackHole** o **VB-Cable**).

### Requisitos previos en macOS:
Para que otras aplicaciones (Discord, Zoom, etc.) escuchen su voz transformada:
1. Instale BlackHole (e.g. `brew install blackhole-2ch`).
2. BlackHole aparecerá como un dispositivo de salida virtual en el script, y como micrófono de entrada en sus aplicaciones de comunicación.

### Uso del Cambiador de Voz:

1. Asegúrese de que su entorno virtual de Python esté activo:
   ```bash
   source .venv/bin/activate
   ```
2. Ejecute el comando. Puede especificar la voz directamente o no pasar parámetros para seleccionarla de una lista interactiva:
   ```bash
   # Opción A: Selección interactiva (Recomendado)
   python live/voice_changer.py

   # Opción B: Especificar la voz directamente
   python live/voice_changer.py --voice beto_carnal
   ```

*Nota: El script validará primero contra la API (`GET /voices`). Si la voz especificada no existe, o si no se especificó ninguna, listará en consola todas las voces disponibles para que seleccione la de su preferencia ingresando su número.*

### Parámetros opcionales:
* `--api-url`: URL personalizada del backend FastAPI (por defecto `http://localhost:8000`).
* `--threshold`: Umbral de energía VAD para detectar cuando empieza a hablar (por defecto `0.015`). Ajuste a un valor más alto si se encuentra en un entorno ruidoso.
* `--silence`: Segundos de silencio consecutivos requeridos para detectar el fin de la frase y activar la transformación (por defecto `0.8`).

