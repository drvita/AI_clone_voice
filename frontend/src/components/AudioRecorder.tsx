import React, { useState, useRef } from "react";

interface AudioRecorderProps {
  onAudioCaptured: (file: File | null, url: string | null) => void;
  label: string;
  disabled?: boolean;
  fileNamePrefix?: string;
  onRecordingStateChange?: (isRecording: boolean) => void;
}

export const AudioRecorder: React.FC<AudioRecorderProps> = ({
  onAudioCaptured,
  label,
  disabled = false,
  fileNamePrefix = "recorded_audio",
  onRecordingStateChange,
}) => {
  const [isRecording, setIsRecording] = useState(false);
  const [recordingUrl, setRecordingUrl] = useState<string | null>(null);
  const [echoCancellation, setEchoCancellation] = useState(false);
  const [noiseSuppression, setNoiseSuppression] = useState(false);
  const [micPermissionError, setMicPermissionError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const changeRecordingState = (state: boolean) => {
    setIsRecording(state);
    if (onRecordingStateChange) {
      onRecordingStateChange(state);
    }
  };

  const startRecording = async () => {
    setMicPermissionError(null);
    setRecordingUrl(null);
    onAudioCaptured(null, null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation,
          noiseSuppression,
          autoGainControl: false, // always disabled for AI voicing
          sampleRate: 48000,
        },
      });

      // Find the best audio container format supported by the browser
      let selectedMimeType = "audio/webm";
      let extension = "webm";
      if (MediaRecorder.isTypeSupported("audio/ogg;codecs=opus")) {
        selectedMimeType = "audio/ogg;codecs=opus";
        extension = "ogg";
      } else if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) {
        selectedMimeType = "audio/webm;codecs=opus";
        extension = "webm";
      } else if (MediaRecorder.isTypeSupported("audio/mp4")) {
        selectedMimeType = "audio/mp4";
        extension = "m4a";
      }

      const recorder = new MediaRecorder(stream, { mimeType: selectedMimeType });
      chunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: selectedMimeType });
        const file = new File([blob], `${fileNamePrefix}.${extension}`, { type: selectedMimeType });
        const url = URL.createObjectURL(blob);
        setRecordingUrl(url);
        onAudioCaptured(file, url);

        // Turn off microphone hardware light
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      changeRecordingState(true);
    } catch (err: any) {
      console.error("Error accessing microphone:", err);
      changeRecordingState(false);

      if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
        setMicPermissionError(
          "No se puede utilizar esta acción por falta de permisos. Por favor, conceda el permiso al micrófono en la barra de direcciones o configuración de su navegador."
        );
      } else {
        setMicPermissionError(`No se pudo acceder al micrófono: ${err.message || err}`);
      }
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
    changeRecordingState(false);
  };

  const clearRecording = () => {
    setMicPermissionError(null);
    changeRecordingState(false);
    if (recordingUrl) {
      URL.revokeObjectURL(recordingUrl);
      setRecordingUrl(null);
    }
    onAudioCaptured(null, null);
  };

  return (
    <div style={{ background: "rgba(255, 255, 255, 0.02)", padding: "1.5rem", borderRadius: "16px", border: "1px solid rgba(255, 255, 255, 0.06)", marginBottom: "1.5rem" }}>
      <label className="form-label" style={{ marginBottom: "1rem", display: "block" }}>{label}</label>

      {/* Audio Filters (Default OFF) */}
      <div style={{ display: "flex", gap: "1.5rem", marginBottom: "1.5rem" }}>
        <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.9rem", color: "var(--text-secondary)", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={echoCancellation}
            onChange={(e) => setEchoCancellation(e.target.checked)}
            disabled={isRecording}
            style={{ accentColor: "var(--accent-color)" }}
          />
          Cancelación de Eco
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.9rem", color: "var(--text-secondary)", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={noiseSuppression}
            onChange={(e) => setNoiseSuppression(e.target.checked)}
            disabled={isRecording}
            style={{ accentColor: "var(--accent-color)" }}
          />
          Reducción de Ruido
        </label>
      </div>

      {/* Recording Buttons */}
      <div style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
        {!isRecording ? (
          <button
            type="button"
            className="btn"
            style={{
              background: "rgba(255, 255, 255, 0.08)",
              color: "var(--text-primary)",
              border: "1px solid rgba(255, 255, 255, 0.15)",
              flex: 1,
            }}
            onClick={startRecording}
            disabled={disabled}
          >
            🔴 Iniciar Grabación
          </button>
        ) : (
          <button
            type="button"
            className="btn"
            style={{
              background: "rgba(230, 57, 70, 0.2)",
              color: "#ffb3b8",
              border: "1px solid rgba(230, 57, 70, 0.4)",
              flex: 1,
              animation: "pulse 1.5s infinite",
            }}
            onClick={stopRecording}
          >
            ⏹️ Detener
          </button>
        )}
        {recordingUrl && !isRecording && (
          <button
            type="button"
            className="btn"
            style={{
              background: "transparent",
              color: "var(--text-secondary)",
              border: "1px solid rgba(255, 255, 255, 0.1)",
            }}
            onClick={clearRecording}
          >
            Descartar
          </button>
        )}
      </div>

      {/* Local recording player */}
      {recordingUrl && !isRecording && (
        <div style={{ marginTop: "1.2rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          <p style={{ fontSize: "0.85rem", fontWeight: 600, color: "var(--success-color)" }}>Muestra grabada lista:</p>
          <audio src={recordingUrl} controls style={{ width: "100%", height: "36px" }} />
        </div>
      )}

      {/* Mic Permission Alerts */}
      {micPermissionError && (
        <div className="alert alert-error" style={{ marginTop: "1rem" }}>
          <div>
            <p style={{ fontWeight: 700, marginBottom: "0.2rem" }}>Permiso de Micrófono Denegado</p>
            <p>{micPermissionError}</p>
          </div>
          <button
            type="button"
            onClick={() => setMicPermissionError(null)}
            style={{
              background: "transparent",
              border: "none",
              color: "#ffb3b8",
              fontSize: "1.2rem",
              cursor: "pointer",
              marginLeft: "auto",
            }}
          >
            ✕
          </button>
        </div>
      )}
    </div>
  );
};
