#!/usr/bin/env python3
import os
import sys
import io
import time
import argparse
import threading
import queue
import requests
import numpy as np
import sounddevice as sd
import soundfile as sf

# --- ANSI Colors for console UI ---
CLR_RESET = "\033[0m"
CLR_BOLD = "\033[1m"
CLR_RED = "\033[91m"
CLR_GREEN = "\033[92m"
CLR_YELLOW = "\033[93m"
CLR_BLUE = "\033[94m"
CLR_CYAN = "\033[96m"

# Configuration
SAMPLE_RATE = 16000  # Qwen ASR works at 16kHz
CHANNELS = 1         # Mono audio
BLOCK_SIZE = 1600    # 100ms blocks

class LiveVoiceChanger:
    def __init__(self, api_url, voice_name, threshold, silence_seconds, input_language="Spanish", output_language="English"):
        self.api_url = api_url.rstrip('/')
        self.voice_name = voice_name
        self.threshold = threshold
        self.silence_seconds = silence_seconds
        self.input_language = input_language
        self.output_language = output_language
        
        self.audio_queue = queue.Queue()
        self.is_running = False
        self.is_playing = False
        
        # VAD state variables
        self.speaking_state = False
        self.accumulated_audio = []
        self.silence_blocks_limit = int(silence_seconds / (BLOCK_SIZE / SAMPLE_RATE))
        self.silent_blocks_count = 0

    def check_api_and_voice(self):
        """Validates that the API is online and the requested voice exists."""
        print(f"{CLR_CYAN}Conectando con la API en {self.api_url}...{CLR_RESET}")
        try:
            # Check root status
            res_root = requests.get(f"{self.api_url}/", timeout=5)
            if res_root.status_code != 200:
                print(f"{CLR_RED}Error: La API respondió con código {res_root.status_code} en la raíz.{CLR_RESET}")
                sys.exit(1)
        except Exception as e:
            print(f"{CLR_RED}Error: No se pudo conectar a la API. Asegúrese de que el backend esté corriendo.{CLR_RESET}")
            print(f"Detalle: {e}")
            sys.exit(1)

        # Validate voice list
        try:
            res_voices = requests.get(f"{self.api_url}/voices", timeout=5)
            if res_voices.status_code == 200:
                voices_list = res_voices.json().get("voices", [])
                if not voices_list:
                    print(f"\n{CLR_RED}Error: No hay voces clonadas registradas en la API.{CLR_RESET}")
                    print(f"{CLR_YELLOW}Por favor, clone una voz primero usando el frontend de Next.js.{CLR_RESET}")
                    sys.exit(1)

                if self.voice_name and self.voice_name in voices_list:
                    print(f"{CLR_GREEN}✓ API conectada. Voz '{self.voice_name}' validada con éxito.{CLR_RESET}")
                else:
                    if self.voice_name:
                        print(f"\n{CLR_RED}La voz especificada '{self.voice_name}' no existe.{CLR_RESET}")
                    
                    print(f"\n{CLR_BOLD}--- Seleccione una Voz de la Lista ---{CLR_RESET}")
                    for idx, voice in enumerate(voices_list, 1):
                        print(f" [{idx}] {voice}")
                    
                    while True:
                        selection = input(f"\nElija una voz ingresando su número [1-{len(voices_list)}]: ").strip()
                        try:
                            val = int(selection)
                            if 1 <= val <= len(voices_list):
                                self.voice_name = voices_list[val - 1]
                                break
                        except ValueError:
                            pass
                        print(f"{CLR_RED}Selección inválida. Intente de nuevo.{CLR_RESET}")
                    
                    print(f"{CLR_GREEN}✓ Voz '{self.voice_name}' seleccionada con éxito.{CLR_RESET}")
            else:
                print(f"{CLR_RED}Error al consultar las voces disponibles: {res_voices.status_code}{CLR_RESET}")
                sys.exit(1)
        except Exception as e:
            print(f"{CLR_RED}Error al validar voces: {e}{CLR_RESET}")
            sys.exit(1)

    def select_devices(self):
        """Displays available audio devices and returns selected input/output device indexes."""
        devices = sd.query_devices()
        print(f"\n{CLR_BOLD}--- Dispositivos de Audio Disponibles ---{CLR_RESET}")
        
        inputs = []
        outputs = []
        for i, dev in enumerate(devices):
            name = dev['name']
            max_in = dev['max_input_channels']
            max_out = dev['max_output_channels']
            
            desc = f"[{i}] {name} (Entradas: {max_in}, Salidas: {max_out})"
            if max_in > 0:
                inputs.append((i, desc))
            if max_out > 0:
                outputs.append((i, desc))

        print(f"\n{CLR_CYAN}Dispositivos de entrada (Micrófonos):{CLR_RESET}")
        for _, desc in inputs:
            print(desc)
            
        print(f"\n{CLR_CYAN}Dispositivos de salida (Altavoces o Virtuales como BlackHole):{CLR_RESET}")
        for _, desc in outputs:
            print(desc)

        # Selection
        def get_selection(prompt, valid_indexes, default):
            while True:
                val = input(f"\n{prompt} [{default}]: ").strip()
                if not val:
                    return default
                try:
                    idx = int(val)
                    if idx in valid_indexes:
                        return idx
                except ValueError:
                    pass
                print(f"{CLR_RED}Selección inválida. Elija un índice de la lista.{CLR_RESET}")

        default_in = sd.default.device[0]
        default_out = sd.default.device[1]
        
        valid_in = [x[0] for x in inputs]
        valid_out = [x[0] for x in outputs]
        
        in_idx = get_selection("Seleccione el dispositivo de ENTRADA", valid_in, default_in)
        out_idx = get_selection("Seleccione el dispositivo de SALIDA", valid_out, default_out)
        
        return in_idx, out_idx

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback from sounddevice stream adding chunks to queue."""
        if status:
            print(status, file=sys.stderr)
        if self.is_running and not self.is_playing:
            self.audio_queue.put(indata.copy())

    def process_voice_change(self, audio_data):
        """Sends the recorded segment to the API and plays back the result."""
        self.is_playing = True
        print(f"\r{CLR_YELLOW}[PROCESANDO] Enviando a la API y transformando...      {CLR_RESET}", end="", flush=True)
        
        # Write memory buffer to WAV format
        wav_io = io.BytesIO()
        sf.write(wav_io, audio_data, SAMPLE_RATE, format='WAV', subtype='PCM_16')
        wav_io.seek(0)
        
        try:
            # Send file to FastAPI router /voices/tts
            files = {'file': ('input.wav', wav_io, 'audio/wav')}
            data = {
                'name': self.voice_name,
                'input_language': self.input_language,
                'output_language': self.output_language
            }
            
            res = requests.post(f"{self.api_url}/voices/tts", data=data, files=files, timeout=30)
            
            if res.status_code == 200:
                print(f"\r{CLR_GREEN}[REPRODUCIENDO] Transmitiendo audio transformador... {CLR_RESET}", end="", flush=True)
                # Read WAV returned from API
                out_data, out_fs = sf.read(io.BytesIO(res.content))
                
                # Asynchronously play to output device
                sd.play(out_data, out_fs)
                sd.wait()  # Wait for playback to finish to avoid echo capture
                print(f"\r{CLR_BLUE}[LISTO] Esperando voz...                           {CLR_RESET}", end="", flush=True)
            else:
                try:
                    err_detail = res.json().get("detail", "Error desconocido")
                except:
                    err_detail = res.text[:100]
                print(f"\r{CLR_RED}[ERROR API] {res.status_code}: {err_detail}           {CLR_RESET}")
        except Exception as e:
            print(f"\r{CLR_RED}[ERROR CONEXIÓN] {e}                               {CLR_RESET}")
        finally:
            # Flush queue to clear any audio captured during playback
            while not self.audio_queue.empty():
                try:
                    self.audio_queue.get_nowait()
                except queue.Empty:
                    break
            self.is_playing = False

    def run(self, input_device, output_device):
        """Main loop that performs energy analysis and runs VAD."""
        self.is_running = True
        sd.default.device = (input_device, output_device)
        
        # Configure input stream
        stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            blocksize=BLOCK_SIZE,
            callback=self._audio_callback
        )
        
        print(f"\n{CLR_GREEN}=== CAMBIADOR DE VOZ EN VIVO INICIADO ==={CLR_RESET}")
        print(f"Hable al micrófono. Umbral de VAD: {self.threshold:.3f}")
        print(f"Presione {CLR_BOLD}Ctrl+C{CLR_RESET} para salir.\n")
        print(f"{CLR_BLUE}[LISTO] Esperando voz...{CLR_RESET}", end="", flush=True)
        
        with stream:
            while self.is_running:
                try:
                    # Non-blocking fetch from queue
                    block = self.audio_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                
                # Compute RMS energy of block
                rms = np.sqrt(np.mean(block**2))
                
                # Create simple visual volume bar
                bar_len = int(rms * 100)
                vol_bar = "o" * min(bar_len, 20)
                
                if rms > self.threshold:
                    if not self.speaking_state:
                        self.speaking_state = True
                        print(f"\n{CLR_RED}[GRABANDO]{CLR_RESET} Habla detectada... ", end="", flush=True)
                    
                    self.accumulated_audio.append(block)
                    self.silent_blocks_count = 0
                    print(f"\r{CLR_RED}[GRABANDO] {vol_bar:<20} {rms:.3f}{CLR_RESET}", end="", flush=True)
                else:
                    if self.speaking_state:
                        self.accumulated_audio.append(block)
                        self.silent_blocks_count += 1
                        print(f"\r{CLR_YELLOW}[ESPERANDO FIN] {vol_bar:<20} {rms:.3f}{CLR_RESET}", end="", flush=True)
                        
                        if self.silent_blocks_count >= self.silence_blocks_limit:
                            # User stopped speaking, package and send
                            self.speaking_state = False
                            full_clip = np.concatenate(self.accumulated_audio, axis=0)
                            self.accumulated_audio = []
                            self.silent_blocks_count = 0
                            
                            # Process voice change in separate thread to keep VAD loop alive
                            proc_thread = threading.Thread(target=self.process_voice_change, args=(full_clip,))
                            proc_thread.start()

def main():
    parser = argparse.ArgumentParser(description="Cambiador de voz en vivo en terminal usando la API Qwen3.")
    parser.add_argument("--api-url", default="http://localhost:8000", help="URL de la API FastAPI.")
    parser.add_argument("--voice", default=None, help="Nombre de la voz clonada (opcional, se listarán si no se especifica).")
    parser.add_argument("--threshold", type=float, default=0.015, help="Umbral de ruido/energía para VAD (ej. 0.015).")
    parser.add_argument("--silence", type=float, default=0.8, help="Segundos de silencio para cortar la frase.")
    parser.add_argument("--input-lang", default="auto", help="Idioma de entrada del audio (default: auto).")
    parser.add_argument("--output-lang", default="English", help="Idioma de salida sintetizado (default: English).")
    
    args = parser.parse_args()
    
    allowed_languages = {"English", "French", "Portuguese", "Spanish", "Italian"}
    if args.input_lang.lower() != "auto" and args.input_lang not in allowed_languages:
        print(f"\033[91mError: Idioma de entrada '{args.input_lang}' no soportado.\033[0m")
        print(f"Idiomas válidos: {sorted(list(allowed_languages))} o 'auto'")
        sys.exit(1)
    if args.output_lang not in allowed_languages:
        print(f"\033[91mError: Idioma de salida '{args.output_lang}' no soportado.\033[0m")
        print(f"Idiomas válidos: {sorted(list(allowed_languages))}")
        sys.exit(1)
        
    changer = LiveVoiceChanger(
        api_url=args.api_url,
        voice_name=args.voice,
        threshold=args.threshold,
        silence_seconds=args.silence,
        input_language=args.input_lang,
        output_language=args.output_lang
    )
    
    # 1. Check API and validate requested voice
    changer.check_api_and_voice()
    
    # 2. Select input/output devices
    in_dev, out_dev = changer.select_devices()
    
    # 3. Run voice changer loop
    try:
        changer.run(in_dev, out_dev)
    except KeyboardInterrupt:
        print(f"\n\n{CLR_YELLOW}Cerrando cambiador de voz...{CLR_RESET}")
    finally:
        changer.is_running = False
        sd.stop()

if __name__ == "__main__":
    main()
