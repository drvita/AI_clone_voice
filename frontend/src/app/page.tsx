"use client";

import React, { useState, useEffect, useRef } from "react";
import { LanguageSelector } from "@/components/LanguageSelector";
import { AudioPlayer } from "@/components/AudioPlayer";
import { AudioRecorder } from "@/components/AudioRecorder";

const API_BASE_URL = "/api";

export default function VoiceDashboard() {
  // Voice list and loading state
  const [voices, setVoices] = useState<string[]>([]);
  const [isLoadingVoices, setIsLoadingVoices] = useState(true);

  // Language States (Default Spanish input / English output, auto for cloning)
  const [cloneLanguage, setCloneLanguage] = useState("auto");
  const [ttsInputLanguage, setTtsInputLanguage] = useState("auto");
  const [ttsOutputLanguage, setTtsOutputLanguage] = useState("English");
  const [supportedLanguages, setSupportedLanguages] = useState<string[]>([
    "Spanish", "English", "French", "Portuguese", "Italian"
  ]);

  // Cloning States
  const [cloneName, setCloneName] = useState("");
  const [cloneSourceMode, setCloneSourceMode] = useState<"upload" | "record">("upload");
  const [cloneFile, setCloneFile] = useState<File | null>(null);
  const [isRecordingClone, setIsRecordingClone] = useState(false);
  const [cloneRecordingUrl, setCloneRecordingUrl] = useState<string | null>(null);
  
  const [isCloning, setIsCloning] = useState(false);
  const [cloneSuccess, setCloneSuccess] = useState<string | null>(null);
  const [cloneError, setCloneError] = useState<string | null>(null);
  const [cloneTranscription, setCloneTranscription] = useState("");

  // TTS States
  const [selectedVoice, setSelectedVoice] = useState("");
  const [ttsMode, setTtsMode] = useState<"text" | "audio">("text");
  const [ttsSourceMode, setTtsSourceMode] = useState<"upload" | "record">("upload");
  const [ttsFile, setTtsFile] = useState<File | null>(null);
  const [isRecordingTts, setIsRecordingTts] = useState(false);
  const [ttsRecordingUrl, setTtsRecordingUrl] = useState<string | null>(null);
  const [ttsText, setTtsText] = useState("");
  
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedAudioUrl, setGeneratedAudioUrl] = useState<string | null>(null);
  const [ttsError, setTtsError] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Drag & drop highlight states
  const [isCloneDragOver, setIsCloneDragOver] = useState(false);
  const [isTtsDragOver, setIsTtsDragOver] = useState(false);

  // Refs for File Inputs
  const cloneFileInputRef = useRef<HTMLInputElement>(null);
  const ttsFileInputRef = useRef<HTMLInputElement>(null);

  // Load voices and languages on mount
  useEffect(() => {
    fetchVoices();
    fetchLanguages();
  }, []);

  const fetchLanguages = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/voices/languages`);
      if (res.ok) {
        const data = await res.json();
        if (data.languages && data.languages.length > 0) {
          setSupportedLanguages(data.languages);
        }
      }
    } catch (err) {
      console.error("Error fetching languages:", err);
    }
  };

  const fetchVoices = async () => {
    setIsLoadingVoices(true);
    try {
      const res = await fetch(`${API_BASE_URL}/voices`);
      if (res.ok) {
        const data = await res.json();
        setVoices(data.voices || []);
        if (data.voices && data.voices.length > 0 && !selectedVoice) {
          setSelectedVoice(data.voices[0]);
        }
      }
    } catch (err) {
      console.error("Error fetching voices:", err);
    } finally {
      setIsLoadingVoices(false);
    }
  };

  // Delete Voice Action
  const handleDeleteVoice = async () => {
    if (!selectedVoice) return;
    if (!confirm(`¿Está seguro de que desea eliminar permanentemente la voz '${selectedVoice}'?`)) {
      return;
    }

    setIsDeleting(true);
    setTtsError(null);

    try {
      const res = await fetch(`${API_BASE_URL}/voices/${encodeURIComponent(selectedVoice)}`, {
        method: "DELETE",
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Error al eliminar la voz");
      }

      // Reset selected voice state
      setSelectedVoice("");
      setGeneratedAudioUrl(null);
      
      // Refresh list
      await fetchVoices();
    } catch (err: any) {
      setTtsError(err.message || "Error al conectar con la API para eliminar la voz.");
    } finally {
      setIsDeleting(false);
    }
  };

  // File cleanup helpers
  const clearCloneFile = () => {
    setCloneFile(null);
    if (cloneRecordingUrl) {
      URL.revokeObjectURL(cloneRecordingUrl);
      setCloneRecordingUrl(null);
    }
    if (cloneFileInputRef.current) {
      cloneFileInputRef.current.value = "";
    }
  };

  const clearTtsFile = () => {
    setTtsFile(null);
    if (ttsRecordingUrl) {
      URL.revokeObjectURL(ttsRecordingUrl);
      setTtsRecordingUrl(null);
    }
    if (ttsFileInputRef.current) {
      ttsFileInputRef.current.value = "";
    }
  };

  // Clone Voice Action
  const handleClone = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cloneName.trim() || !cloneFile) {
      setCloneError("Por favor proporcione un nombre y grabe o cargue un archivo de audio.");
      return;
    }

    setIsCloning(true);
    setCloneError(null);
    setCloneSuccess(null);
    setCloneTranscription("");

    const formData = new FormData();
    formData.append("file", cloneFile);
    formData.append("language", cloneLanguage);

    try {
      const res = await fetch(`${API_BASE_URL}/voices?name=${encodeURIComponent(cloneName.trim())}`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Error al clonar la voz");
      }

      setCloneSuccess(`¡Voz '${data.name}' clonada y guardada con éxito!`);
      setCloneTranscription(data.transcription || "");
      setCloneName("");
      clearCloneFile();
      
      // Refresh voices list and select new voice
      await fetchVoices();
      setSelectedVoice(data.name);
    } catch (err: any) {
      setCloneError(err.message || "Error al conectar con la API de clonación.");
    } finally {
      setIsCloning(false);
    }
  };

  // TTS Synthesis Action
  const handleTts = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedVoice) {
      setTtsError("Por favor, seleccione una voz de la lista o clone una primero.");
      return;
    }

    if (ttsMode === "text" && !ttsText.trim()) {
      setTtsError("Por favor ingrese el texto a sintetizar.");
      return;
    }

    if (ttsMode === "audio" && !ttsFile) {
      setTtsError("Por favor grabe o cargue un archivo de audio para transcribir.");
      return;
    }

    setIsGenerating(true);
    setTtsError(null);
    setGeneratedAudioUrl(null);

    const formData = new FormData();
    formData.append("name", selectedVoice);
    if (ttsMode === "text") {
      formData.append("text", ttsText);
    } else if (ttsFile) {
      formData.append("file", ttsFile);
    }

    // Add translation languages
    formData.append("input_language", ttsInputLanguage);
    formData.append("output_language", ttsOutputLanguage);

    try {
      const res = await fetch(`${API_BASE_URL}/voices/tts`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Error durante la síntesis de voz");
      }

      const audioBlob = await res.blob();
      const audioUrl = URL.createObjectURL(audioBlob);
      setGeneratedAudioUrl(audioUrl);
    } catch (err: any) {
      setTtsError(err.message || "Error al conectar con el servicio de síntesis.");
    } finally {
      setIsGenerating(false);
    }
  };

  // Drag & drop handlers
  const handleDragOver = (e: React.DragEvent, setDragOver: (b: boolean) => void) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent, setDragOver: (b: boolean) => void) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleDrop = (
    e: React.DragEvent,
    setFile: (f: File) => void,
    setDragOver: (b: boolean) => void
  ) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      setFile(file);
    }
  };

  return (
    <div className="container">
      {/* Hero Header */}
      <header style={{ textAlign: "center", marginBottom: "3rem", marginTop: "1rem" }}>
        <h1 style={{
          fontSize: "3.2rem",
          fontWeight: 800,
          background: "var(--accent-gradient)",
          WebkitBackgroundClip: "text",
          WebkitTextFillColor: "transparent",
          marginBottom: "0.5rem"
        }}>
          Qwen3 Voice Engine
        </h1>
        <p style={{ color: "var(--text-secondary)", fontSize: "1.15rem", fontWeight: 400 }}>
          Clonación de voces inteligente y síntesis TTS con modelos Qwen3 de última generación
        </p>
      </header>



      {/* Main Dashboard Cards */}
      <main style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(450px, 1fr))",
        gap: "2.5rem",
        alignItems: "start"
      }}>
        {/* Card 1: Clone Voice */}
        <section className="glass-card">
          <h2 style={{ fontSize: "1.8rem", marginBottom: "1.5rem", fontWeight: 700 }}>
            🎤 Clonar Nueva Voz
          </h2>
          <form onSubmit={handleClone}>
            <div className="form-group">
              <label className="form-label" htmlFor="clone-name">
                Nombre Identificador
              </label>
              <input
                id="clone-name"
                className="form-input"
                type="text"
                placeholder="Ej. beto_carnal"
                value={cloneName}
                onChange={(e) => setCloneName(e.target.value)}
                disabled={isCloning}
                required
              />
            </div>

            <LanguageSelector
              id="clone-language"
              label="Idioma del Audio de Referencia"
              value={cloneLanguage}
              onChange={setCloneLanguage}
              disabled={isCloning}
              languages={supportedLanguages}
              showAuto={true}
            />

            {/* Toggle Input Mode: Upload vs Record */}
            <div style={{
              display: "flex",
              background: "rgba(255, 255, 255, 0.04)",
              borderRadius: "12px",
              padding: "0.3rem",
              marginBottom: "1.2rem"
            }}>
              <button
                type="button"
                style={{
                  flex: 1,
                  padding: "0.5rem",
                  borderRadius: "9px",
                  border: "none",
                  background: cloneSourceMode === "upload" ? "rgba(255, 255, 255, 0.1)" : "transparent",
                  color: cloneSourceMode === "upload" ? "#fff" : "var(--text-secondary)",
                  cursor: "pointer",
                  fontWeight: 600,
                  fontSize: "0.9rem",
                  transition: "all 0.2s"
                }}
                onClick={() => {
                  setCloneSourceMode("upload");
                  clearCloneFile();
                }}
                disabled={isCloning || isRecordingClone}
              >
                📁 Subir Archivo
              </button>
              <button
                type="button"
                style={{
                  flex: 1,
                  padding: "0.5rem",
                  borderRadius: "9px",
                  border: "none",
                  background: cloneSourceMode === "record" ? "rgba(255, 255, 255, 0.1)" : "transparent",
                  color: cloneSourceMode === "record" ? "#fff" : "var(--text-secondary)",
                  cursor: "pointer",
                  fontWeight: 600,
                  fontSize: "0.9rem",
                  transition: "all 0.2s"
                }}
                onClick={() => {
                  setCloneSourceMode("record");
                  setCloneFile(null);
                }}
                disabled={isCloning || isRecordingClone}
              >
                🎙️ Grabar Audio
              </button>
            </div>

            {/* Audio source rendering */}
            {cloneSourceMode === "upload" ? (
              <div className="form-group">
                <label className="form-label">Archivo de Audio de Referencia</label>
                <input
                  type="file"
                  ref={cloneFileInputRef}
                  style={{ display: "none" }}
                  accept=".mp3,.wav,.m4a,.ogg,.webm"
                  onChange={(e) => {
                    if (e.target.files && e.target.files.length > 0) {
                      setCloneFile(e.target.files[0]);
                    }
                  }}
                  disabled={isCloning}
                />
                <div
                  className={`dropzone ${isCloneDragOver ? "dragover" : ""}`}
                  onDragOver={(e) => handleDragOver(e, setIsCloneDragOver)}
                  onDragLeave={(e) => handleDragLeave(e, setIsCloneDragOver)}
                  onDrop={(e) => handleDrop(e, setCloneFile, setIsCloneDragOver)}
                  onClick={() => cloneFileInputRef.current?.click()}
                >
                  <div className="dropzone-icon">📥</div>
                  {cloneFile ? (
                    <div>
                      <p style={{ fontWeight: 600, color: "var(--text-primary)" }}>{cloneFile.name}</p>
                      <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                        {(cloneFile.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </div>
                  ) : (
                    <div>
                      <p style={{ fontWeight: 500 }}>Arrastra tu archivo aquí o haz clic para buscar</p>
                      <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                        Formatos soportados: WAV, MP3, M4A, OGG, WEBM
                      </p>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <AudioRecorder
                label="Grabar Muestra de Voz"
                onAudioCaptured={(file, url) => {
                  setCloneFile(file);
                  setCloneRecordingUrl(url);
                }}
                onRecordingStateChange={setIsRecordingClone}
                disabled={isCloning}
                fileNamePrefix="recorded_voice"
              />
            )}

            <button
              className="btn btn-primary"
              type="submit"
              style={{ width: "100%", marginTop: "1rem" }}
              disabled={isCloning || isRecordingClone || !cloneFile}
            >
              {isCloning ? (
                <>
                  <div className="spinner" />
                  <span>Procesando clonación...</span>
                </>
              ) : (
                "Clonar y Registrar Voz"
              )}
            </button>
          </form>

          {/* Response Alerts */}
          {cloneSuccess && (
            <div className="alert alert-success">
              <div>
                <p style={{ fontWeight: 700, marginBottom: "0.2rem" }}>{cloneSuccess}</p>
                {cloneTranscription && (
                  <p style={{ fontSize: "0.9rem", color: "rgba(255, 255, 255, 0.85)" }}>
                    <strong>Transcripción:</strong> "{cloneTranscription}"
                  </p>
                )}
              </div>
            </div>
          )}

          {cloneError && (
            <div className="alert alert-error">
              <p>⚠️ {cloneError}</p>
            </div>
          )}
        </section>

        {/* Card 2: Text to Speech */}
        <section className="glass-card">
          <h2 style={{ fontSize: "1.8rem", marginBottom: "1.5rem", fontWeight: 700 }}>
            ⚡ Sintetizar Voz (TTS)
          </h2>
          <form onSubmit={handleTts}>
            <div className="form-group">
              <label className="form-label" htmlFor="voice-selector">
                Seleccionar Voz Clonada
              </label>
              {isLoadingVoices ? (
                <div style={{ padding: "0.8rem", color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                  Cargando voces disponibles...
                </div>
              ) : (
                <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
                  <select
                    id="voice-selector"
                    className="form-select"
                    value={selectedVoice}
                    onChange={(e) => setSelectedVoice(e.target.value)}
                    disabled={isGenerating || isDeleting || isRecordingTts}
                    style={{ flex: 1 }}
                  >
                    {voices.length === 0 ? (
                      <option value="">No hay voces registradas. ¡Clone una primero!</option>
                    ) : (
                      voices.map((voice) => (
                        <option key={voice} value={voice}>
                          {voice}
                        </option>
                      ))
                    )}
                  </select>
                  {selectedVoice && (
                    <button
                      type="button"
                      className="btn"
                      style={{
                        background: "rgba(230, 57, 70, 0.15)",
                        color: "#ffb3b8",
                        border: "1px solid rgba(230, 57, 70, 0.2)",
                        padding: "0.9rem 1.2rem",
                        height: "48px",
                        whiteSpace: "nowrap"
                      }}
                      onClick={handleDeleteVoice}
                      disabled={isGenerating || isDeleting || isRecordingTts}
                    >
                      {isDeleting ? "Eliminando..." : "🗑️ Eliminar"}
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* Language Selectors */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1.5rem" }}>
              <LanguageSelector
                id="tts-input-language"
                label="Idioma de Entrada (Texto/Audio)"
                value={ttsInputLanguage}
                onChange={setTtsInputLanguage}
                disabled={isGenerating || isRecordingTts}
                languages={supportedLanguages}
                showAuto={true}
              />
              <LanguageSelector
                id="tts-output-language"
                label="Idioma de Salida (Síntesis)"
                value={ttsOutputLanguage}
                onChange={setTtsOutputLanguage}
                disabled={isGenerating || isRecordingTts}
                languages={supportedLanguages}
                showAuto={false}
              />
            </div>

            {/* Toggle Modes: Text vs Audio */}
            <div style={{
              display: "flex",
              background: "rgba(255, 255, 255, 0.04)",
              borderRadius: "12px",
              padding: "0.3rem",
              marginBottom: "1.5rem"
            }}>
              <button
                type="button"
                style={{
                  flex: 1,
                  padding: "0.6rem",
                  borderRadius: "9px",
                  border: "none",
                  background: ttsMode === "text" ? "rgba(255, 255, 255, 0.1)" : "transparent",
                  color: ttsMode === "text" ? "#fff" : "var(--text-secondary)",
                  cursor: "pointer",
                  fontWeight: 600,
                  transition: "all 0.2s"
                }}
                onClick={() => setTtsMode("text")}
                disabled={isGenerating || isRecordingTts}
              >
                📝 Usar Texto
              </button>
              <button
                type="button"
                style={{
                  flex: 1,
                  padding: "0.6rem",
                  borderRadius: "9px",
                  border: "none",
                  background: ttsMode === "audio" ? "rgba(255, 255, 255, 0.1)" : "transparent",
                  color: ttsMode === "audio" ? "#fff" : "var(--text-secondary)",
                  cursor: "pointer",
                  fontWeight: 600,
                  transition: "all 0.2s"
                }}
                onClick={() => setTtsMode("audio")}
                disabled={isGenerating || isRecordingTts}
              >
                🎙️ Usar Audio
              </button>
            </div>

            {/* Conditional input fields */}
            {ttsMode === "text" ? (
              <div className="form-group">
                <label className="form-label" htmlFor="tts-text">
                  Texto a Sintetizar
                </label>
                <textarea
                  id="tts-text"
                  className="form-textarea"
                  placeholder="Ingrese el texto que desea que el modelo de voz hable..."
                  value={ttsText}
                  onChange={(e) => setTtsText(e.target.value)}
                  disabled={isGenerating}
                  required
                />
              </div>
            ) : (
              <div className="form-group">
                {/* Secondary Toggle: Upload File vs Record Sample for TTS */}
                <div style={{
                  display: "flex",
                  background: "rgba(255, 255, 255, 0.02)",
                  borderRadius: "10px",
                  padding: "0.25rem",
                  marginBottom: "1rem",
                  border: "1px solid rgba(255, 255, 255, 0.05)"
                }}>
                  <button
                    type="button"
                    style={{
                      flex: 1,
                      padding: "0.45rem",
                      borderRadius: "7px",
                      border: "none",
                      background: ttsSourceMode === "upload" ? "rgba(255, 255, 255, 0.08)" : "transparent",
                      color: ttsSourceMode === "upload" ? "#fff" : "var(--text-secondary)",
                      cursor: "pointer",
                      fontWeight: 600,
                      fontSize: "0.85rem",
                      transition: "all 0.2s"
                    }}
                    onClick={() => {
                      setTtsSourceMode("upload");
                      clearTtsFile();
                    }}
                    disabled={isGenerating || isRecordingTts}
                  >
                    📁 Subir Archivo
                  </button>
                  <button
                    type="button"
                    style={{
                      flex: 1,
                      padding: "0.45rem",
                      borderRadius: "7px",
                      border: "none",
                      background: ttsSourceMode === "record" ? "rgba(255, 255, 255, 0.08)" : "transparent",
                      color: ttsSourceMode === "record" ? "#fff" : "var(--text-secondary)",
                      cursor: "pointer",
                      fontWeight: 600,
                      fontSize: "0.85rem",
                      transition: "all 0.2s"
                    }}
                    onClick={() => {
                      setTtsSourceMode("record");
                      setTtsFile(null);
                    }}
                    disabled={isGenerating || isRecordingTts}
                  >
                    🎙️ Grabar Audio
                  </button>
                </div>

                {ttsSourceMode === "upload" ? (
                  <>
                    <input
                      type="file"
                      ref={ttsFileInputRef}
                      style={{ display: "none" }}
                      accept=".mp3,.wav,.m4a,.ogg,.webm"
                      onChange={(e) => {
                        if (e.target.files && e.target.files.length > 0) {
                          setTtsFile(e.target.files[0]);
                        }
                      }}
                      disabled={isGenerating}
                    />
                    <div
                      className={`dropzone ${isTtsDragOver ? "dragover" : ""}`}
                      onDragOver={(e) => handleDragOver(e, setIsTtsDragOver)}
                      onDragLeave={(e) => handleDragLeave(e, setIsTtsDragOver)}
                      onDrop={(e) => handleDrop(e, setTtsFile, setIsTtsDragOver)}
                      onClick={() => ttsFileInputRef.current?.click()}
                    >
                      <div className="dropzone-icon">🎵</div>
                      {ttsFile ? (
                        <div>
                          <p style={{ fontWeight: 600, color: "var(--text-primary)" }}>{ttsFile.name}</p>
                          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                            {(ttsFile.size / 1024 / 1024).toFixed(2)} MB
                          </p>
                        </div>
                      ) : (
                        <div>
                          <p style={{ fontWeight: 500 }}>Arrastra tu archivo aquí o haz clic para buscar</p>
                          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                            Formatos soportados: WAV, MP3, M4A, OGG, WEBM
                          </p>
                        </div>
                      )}
                    </div>
                  </>
                ) : (
                  <AudioRecorder
                    label="Grabar Audio de Entrada"
                    onAudioCaptured={(file, url) => {
                      setTtsFile(file);
                      setTtsRecordingUrl(url);
                    }}
                    onRecordingStateChange={setIsRecordingTts}
                    disabled={isGenerating}
                    fileNamePrefix="recorded_tts_input"
                  />
                )}
              </div>
            )}

            <button
              className="btn btn-primary"
              type="submit"
              style={{ width: "100%", marginTop: "1.2rem" }}
              disabled={isGenerating || isRecordingTts || (ttsMode === "audio" && !ttsFile)}
            >
              {isGenerating ? (
                <>
                  <div className="spinner" />
                  <span>Sintetizando audio...</span>
                </>
              ) : (
                "Sintetizar y Generar Voz"
              )}
            </button>
          </form>

          {/* Audio Output Result */}
          {generatedAudioUrl && (
            <AudioPlayer
              src={generatedAudioUrl}
              title="¡Audio Sintetizado Exitosamente!"
              downloadName={`${selectedVoice || "output"}_synthesized.wav`}
            />
          )}

          {ttsError && (
            <div className="alert alert-error">
              <p>⚠️ {ttsError}</p>
            </div>
          )}
        </section>
      </main>

      <footer style={{
        marginTop: "4rem",
        textAlign: "center",
        color: "var(--text-secondary)",
        fontSize: "0.85rem",
        opacity: 0.7
      }}>
        Desarrollado con FastAPI, Next.js y modelos Qwen3 ASR/TTS. Ingeniero © 2026.
      </footer>

      {/* Animation pulse styles */}
      <style jsx global>{`
        @keyframes pulse {
          0% {
            box-shadow: 0 0 0 0 rgba(230, 57, 70, 0.4);
          }
          70% {
            box-shadow: 0 0 0 10px rgba(230, 57, 70, 0);
          }
          100% {
            box-shadow: 0 0 0 0 rgba(230, 57, 70, 0);
          }
        }
      `}</style>
    </div>
  );
}
