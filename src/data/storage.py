"""Local filesystem storage backend with strict path-traversal protection."""

from __future__ import annotations

import os
import re
from pathlib import Path

SAFE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}\Z")
SAFE_SUBDIR_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}\Z")
SAFE_FILENAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}\Z")


class UnsafePathError(ValueError):
    """Raised when a name, subdirectory, or filename violates path-safety rules."""


class LocalStorageBackend:
    """Stores voice assets and generated audio inside explicitly bounded directories."""

    def __init__(
        self,
        base_dir: str | Path,
        saved_voices_dir: str | Path | None = None,
        generated_audio_dir: str | Path | None = None,
    ) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.saved_voices_dir = (
            Path(saved_voices_dir).resolve()
            if saved_voices_dir is not None
            else (self.base_dir / "saved_voices").resolve()
        )
        self.generated_audio_dir = (
            Path(generated_audio_dir).resolve()
            if generated_audio_dir is not None
            else (self.base_dir / "generated_audio").resolve()
        )
        self._dir_map: dict[str, Path] = {
            "saved_voices": self.saved_voices_dir,
            "generated_audio": self.generated_audio_dir,
        }
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.saved_voices_dir.mkdir(parents=True, exist_ok=True)
        self.generated_audio_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_root(self, subdir: str) -> Path:
        if not subdir or not SAFE_SUBDIR_PATTERN.match(subdir):
            raise UnsafePathError(f"Invalid storage subdirectory: {subdir!r}")
        if subdir in self._dir_map:
            root = self._dir_map[subdir]
            root.mkdir(parents=True, exist_ok=True)
            return root
        candidate = (self.base_dir / subdir).resolve()
        if not candidate.is_relative_to(self.base_dir):
            raise UnsafePathError(f"Subdirectory escapes base storage: {subdir!r}")
        candidate.mkdir(parents=True, exist_ok=True)
        return candidate

    def is_accessible(self) -> bool:
        try:
            self._ensure_dirs()
            return (
                self.base_dir.is_dir()
                and self.saved_voices_dir.is_dir()
                and self.generated_audio_dir.is_dir()
                and os.access(self.saved_voices_dir, os.R_OK | os.W_OK)
                and os.access(self.generated_audio_dir, os.R_OK | os.W_OK)
            )
        except OSError:
            return False

    def sanitize_name(self, name: str) -> str:
        """Validate a logical identifier against ^[a-zA-Z0-9_-]{1,64}$."""
        if not isinstance(name, str):
            raise UnsafePathError("Name must be a string.")
        stripped = name.strip()
        if ".." in stripped or "/" in stripped or "\\" in stripped:
            raise UnsafePathError(f"Path traversal sequence rejected in name: {name!r}")
        if not SAFE_NAME_PATTERN.match(stripped):
            raise UnsafePathError(
                f"Invalid name {name!r}. Use 1-64 characters: letters, digits, '_' or '-'."
            )
        return stripped

    def _sanitize_filename(self, filename: str) -> str:
        if not isinstance(filename, str):
            raise UnsafePathError("Filename must be a string.")
        if ".." in filename or "/" in filename or "\\" in filename or "\x00" in filename:
            raise UnsafePathError(f"Path traversal sequence rejected in filename: {filename!r}")
        if not SAFE_FILENAME_PATTERN.match(filename):
            raise UnsafePathError(f"Invalid filename: {filename!r}")
        return filename

    def resolve_safe_path(self, subdir: str, filename: str) -> Path:
        root = self._resolve_root(subdir)
        safe_filename = self._sanitize_filename(filename)
        candidate = (root / safe_filename).resolve()
        if not candidate.is_relative_to(root):
            raise UnsafePathError(f"Resolved path escapes storage root: {filename!r}")
        return candidate

    def save_bytes(self, subdir: str, filename: str, data: bytes) -> Path:
        target = self.resolve_safe_path(subdir, filename)
        target.write_bytes(data)
        return target

    def read_bytes(self, subdir: str, filename: str) -> bytes:
        target = self.resolve_safe_path(subdir, filename)
        if not target.is_file():
            raise FileNotFoundError(f"File not found in {subdir}: {filename}")
        return target.read_bytes()

    def delete_file(self, subdir: str, filename: str) -> bool:
        target = self.resolve_safe_path(subdir, filename)
        if not target.exists():
            return False
        if target.is_file() or target.is_symlink():
            target.unlink()
            return True
        return False

    def exists(self, subdir: str, filename: str) -> bool:
        target = self.resolve_safe_path(subdir, filename)
        return target.is_file()

    def save_generated_audio(self, audio_id: str, wav_bytes: bytes) -> Path:
        safe_id = self.sanitize_name(audio_id)
        return self.save_bytes("generated_audio", f"{safe_id}.wav", wav_bytes)

    def get_generated_audio(self, audio_id: str) -> bytes:
        safe_id = self.sanitize_name(audio_id)
        return self.read_bytes("generated_audio", f"{safe_id}.wav")
