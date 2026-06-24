import React from "react";

interface AudioPlayerProps {
  src: string;
  title: string;
  downloadName?: string;
}

export const AudioPlayer: React.FC<AudioPlayerProps> = ({
  src,
  title,
  downloadName = "output.wav",
}) => {
  return (
    <div className="audio-result">
      <p style={{ fontWeight: 700, fontSize: "0.95rem", color: "var(--success-color)" }}>
        {title}
      </p>
      <audio controls src={src} className="custom-audio" />
      <a
        href={src}
        download={downloadName}
        className="btn btn-primary"
        style={{ padding: "0.7rem 1.2rem", fontSize: "0.9rem", textDecoration: "none" }}
      >
        📥 Descargar Archivo WAV
      </a>
    </div>
  );
};
