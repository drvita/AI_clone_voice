import os
import shutil
import torch
from typing import Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, Request, Query, Form
from fastapi.responses import StreamingResponse
from app import config

router = APIRouter(prefix="/voices", tags=["voices"])

@router.get("", response_model=dict)
async def list_voices():
    """
    Lista los nombres de todas las voces clonadas disponibles para síntesis.
    """
    try:
        if not os.path.exists(config.SAVED_VOICES_DIR):
            return {"voices": []}
            
        files = os.listdir(config.SAVED_VOICES_DIR)
        voices = []
        for file in files:
            if file.endswith("_voice.pt"):
                # Extrae el nombre base (ej. 'beto_carnal_voice.pt' -> 'beto_carnal')
                voice_name = file[:-9]
                voices.append(voice_name)
                
        voices.sort()
        return {"voices": voices}
    except Exception as e:
        print(f"Error al listar voces: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error al listar las voces guardadas: {str(e)}"
        )

@router.post("/clone")
async def clone_voice(
    request: Request,
    name: str = Query(..., description="Nombre identificador para la voz clonada"),
    file: UploadFile = File(..., description="Archivo de audio de referencia (.mp3, .wav, o .m4a)")
):
    # 1. Validate file extension and content type
    file_ext = file.filename.split(".")[-1].lower() if file.filename else ""
    if file_ext not in config.SUPPORTED_AUDIO_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato de audio no soportado. Formatos válidos: {config.SUPPORTED_AUDIO_FORMATS}"
        )
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(
            status_code=400,
            detail=f"El archivo enviado debe ser de tipo audio. Content-Type actual: {file.content_type}"
        )

    # 2. Validate duplicate name
    vox_path = os.path.join(config.SAVED_VOICES_DIR, f"{name}_voice.pt")
    if os.path.exists(vox_path):
        raise HTTPException(
            status_code=400,
            detail=f"La voz clonada con el nombre '{name}' ya existe."
        )

    # 3. Create temp directory in workspace and save uploaded file
    temp_dir = os.path.join(config.BASE_DIR, "temp_uploads")
    os.makedirs(temp_dir, exist_ok=True)
    
    # Generate temporary local path
    temp_file_path = os.path.join(temp_dir, f"temp_{name}.{file_ext}")
    
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Validate that the file is not empty
        if os.path.getsize(temp_file_path) == 0:
            raise HTTPException(
                status_code=400,
                detail="El archivo de audio de referencia está vacío."
            )
            
        # 4. Transcribe audio
        asr_service = request.app.state.asr_service
        tts_service = request.app.state.tts_service
        
        print(f"Transcribiendo audio de referencia para '{name}'...")
        transcription = asr_service.transcribe(temp_file_path)
        if not transcription.strip():
            raise HTTPException(
                status_code=400,
                detail="No se pudo extraer transcripción del audio de referencia. El audio podría estar vacío o con ruido."
            )
        print(f"Transcripción exitosa: '{transcription}'")
        
        # 5. Clone voice using the transcript
        print(f"Generando y guardando embedding de voz para '{name}'...")
        saved_path = tts_service.clone_voice(temp_file_path, transcription, name)
        
        return {
            "success": True,
            "message": "Clonación completada y guardada con éxito.",
            "name": name,
            "transcription": transcription
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error durante la clonación de la voz: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno durante la clonación: {str(e)}"
        )
        
    finally:
        # Clean up temporary upload file
        if os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception as cleanup_err:
                print(f"Error al limpiar archivo temporal: {cleanup_err}")

@router.post("/tts")
async def text_to_speech(
    request: Request,
    name: str = Form(..., description="Nombre de la voz clonada a cargar"),
    text: Optional[str] = Form(None, description="Texto a sintetizar"),
    file: Optional[UploadFile] = File(None, description="Opcional: Audio a transcribir y sintetizar")
):
    # 1. Validate that we have at least text or file
    if not text and not file:
        raise HTTPException(
            status_code=400,
            detail="Debe proporcionar el parámetro 'text' o cargar un archivo de audio 'file'."
        )

    # 2. Validate that the voice embedding exists
    vox_path = os.path.join(config.SAVED_VOICES_DIR, f"{name}_voice.pt")
    if not os.path.exists(vox_path):
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró la voz clonada '{name}'. Por favor, clónela primero."
        )

    # 3. If file is provided, validate it's audio and transcribe it
    if file:
        file_ext = file.filename.split(".")[-1].lower() if file.filename else ""
        if file_ext not in config.SUPPORTED_AUDIO_FORMATS:
            raise HTTPException(
                status_code=400,
                detail=f"Formato de audio no soportado para transcripción. Formatos válidos: {config.SUPPORTED_AUDIO_FORMATS}"
            )
        if not file.content_type or not file.content_type.startswith("audio/"):
            raise HTTPException(
                status_code=400,
                detail=f"El archivo enviado para transcripción debe ser de tipo audio. Content-Type actual: {file.content_type}"
            )
            
        temp_dir = os.path.join(config.BASE_DIR, "temp_uploads")
        os.makedirs(temp_dir, exist_ok=True)
        temp_file_path = os.path.join(temp_dir, f"temp_tts_{name}.{file_ext}")
        
        try:
            with open(temp_file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
                
            # Validate that the file is not empty
            if os.path.getsize(temp_file_path) == 0:
                raise HTTPException(
                    status_code=400,
                    detail="El archivo de audio enviado para transcripción está vacío."
                )
                
            asr_service = request.app.state.asr_service
            print(f"Transcribiendo audio de entrada para TTS...")
            transcription = asr_service.transcribe(temp_file_path)
            if not transcription.strip():
                raise HTTPException(
                    status_code=400,
                    detail="No se pudo extraer transcripción del audio de entrada."
                )
            text = transcription
            
        finally:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception as cleanup_err:
                    print(f"Error al limpiar archivo temporal de TTS: {cleanup_err}")

    # 4. Load the voice embedding
    try:
        device = request.app.state.tts_service.device
        print(f"Cargando embedding de voz '{name}' desde {vox_path}...")
        voice_clone_prompt = torch.load(vox_path, map_location=device, weights_only=False)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al cargar el embedding de voz: {str(e)}"
        )

    # 5. Synthesize speech using the text
    try:
        tts_service = request.app.state.tts_service
        wav_bytes = tts_service.generate_speech(text, voice_clone_prompt)
        
        import io
        return StreamingResponse(
            io.BytesIO(wav_bytes),
            media_type="audio/wav",
            headers={"Content-Disposition": f"attachment; filename={name}_output.wav"}
        )
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error durante la síntesis TTS: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno durante la síntesis de voz: {str(e)}"
        )

@router.delete("/{name}", response_model=dict)
async def delete_voice(name: str):
    """
    Elimina una voz clonada guardada por su nombre identificador.
    """
    vox_path = os.path.join(config.SAVED_VOICES_DIR, f"{name}_voice.pt")
    if not os.path.exists(vox_path):
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró la voz clonada '{name}' para eliminar."
        )
    try:
        os.remove(vox_path)
        return {
            "success": True,
            "message": f"Voz '{name}' eliminada con éxito."
        }
    except Exception as e:
        print(f"Error al eliminar la voz {name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno al eliminar el archivo de voz: {str(e)}"
        )

