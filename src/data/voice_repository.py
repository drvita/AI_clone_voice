"""Versioned VoiceRepository storing voice embeddings and metadata.json."""

from __future__ import annotations

import io
import json
from typing import Any

from src.data.protocols import StorageBackend

METADATA_FILENAME = "metadata.json"
METADATA_SUBDIR = "saved_voices"
METADATA_SCHEMA_VERSION = 1


def migrate_metadata(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Expand & Contract migrator from legacy flat v0 dict to versioned v1 schema."""
    if not isinstance(raw_data, dict):
        return {"schema_version": METADATA_SCHEMA_VERSION, "voices": {}}

    version = raw_data.get("schema_version")
    if version == METADATA_SCHEMA_VERSION and isinstance(raw_data.get("voices"), dict):
        return raw_data

    # Legacy v0 format: top-level mapping {voice_name: {metadata...}}
    voices: dict[str, dict[str, Any]] = {}
    for key, value in raw_data.items():
        if key == "schema_version":
            continue
        if isinstance(value, dict):
            voices[key] = value
    return {
        "schema_version": METADATA_SCHEMA_VERSION,
        "voices": voices,
    }


def downgrade_metadata_v1_to_v0(data: dict[str, Any]) -> dict[str, Any]:
    """Reversible downgrade helper from v1 schema back to flat v0 mapping."""
    voices = data.get("voices", {})
    if not isinstance(voices, dict):
        return {}
    return dict(voices)


class VoiceRepository:
    """Manages CRUD of voice embeddings (.pt) and versioned metadata.json."""

    def __init__(
        self,
        storage: StorageBackend,
        *,
        use_mock_serialization: bool = False,
    ) -> None:
        self._storage = storage
        self._use_mock_serialization = use_mock_serialization

    def _embedding_filename(self, name: str) -> str:
        safe_name = self._storage.sanitize_name(name)
        return f"{safe_name}_voice.pt"

    def _load_index(self) -> dict[str, Any]:
        if not self._storage.exists(METADATA_SUBDIR, METADATA_FILENAME):
            return {"schema_version": METADATA_SCHEMA_VERSION, "voices": {}}
        raw_bytes = self._storage.read_bytes(METADATA_SUBDIR, METADATA_FILENAME)
        try:
            raw_data = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {"schema_version": METADATA_SCHEMA_VERSION, "voices": {}}
        migrated = migrate_metadata(raw_data)
        if raw_data != migrated:
            self._save_index(migrated)
        return migrated

    def _save_index(self, index: dict[str, Any]) -> None:
        payload = {
            "schema_version": METADATA_SCHEMA_VERSION,
            "voices": index.get("voices", {}),
        }
        encoded = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8")
        self._storage.save_bytes(METADATA_SUBDIR, METADATA_FILENAME, encoded)

    def _serialize_embedding(self, embedding: Any) -> bytes:
        if self._use_mock_serialization:
            return json.dumps(embedding, ensure_ascii=False, sort_keys=True).encode("utf-8")
        import torch

        buffer = io.BytesIO()
        torch.save(embedding, buffer)
        return buffer.getvalue()

    def _deserialize_embedding(self, raw_bytes: bytes) -> Any:
        if self._use_mock_serialization:
            return json.loads(raw_bytes.decode("utf-8"))
        import torch

        buffer = io.BytesIO(raw_bytes)
        return torch.load(buffer, weights_only=False)

    def save_voice(
        self,
        name: str,
        embedding: Any,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        safe_name = self._storage.sanitize_name(name)
        embedding_file = self._embedding_filename(safe_name)
        embedding_bytes = self._serialize_embedding(embedding)
        self._storage.save_bytes(METADATA_SUBDIR, embedding_file, embedding_bytes)

        record = dict(metadata)
        record["name"] = safe_name
        record.setdefault("label", safe_name)
        record["embedding_file"] = embedding_file

        index = self._load_index()
        index["voices"][safe_name] = record
        self._save_index(index)
        return record

    def get_voice(self, name: str) -> tuple[Any, dict[str, Any]]:
        safe_name = self._storage.sanitize_name(name)
        index = self._load_index()
        record = index["voices"].get(safe_name)
        embedding_file = self._embedding_filename(safe_name)
        if record is None or not self._storage.exists(METADATA_SUBDIR, embedding_file):
            raise FileNotFoundError(f"Voice not found: {safe_name}")
        embedding_bytes = self._storage.read_bytes(METADATA_SUBDIR, embedding_file)
        embedding = self._deserialize_embedding(embedding_bytes)
        return embedding, dict(record)

    def list_voices(self) -> list[dict[str, Any]]:
        index = self._load_index()
        voices = list(index["voices"].values())
        voices.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return voices

    def delete_voice(self, name: str) -> bool:
        safe_name = self._storage.sanitize_name(name)
        index = self._load_index()
        existed_in_index = safe_name in index["voices"]
        if existed_in_index:
            del index["voices"][safe_name]
            self._save_index(index)
        existed_file = self._storage.delete_file(
            METADATA_SUBDIR, self._embedding_filename(safe_name)
        )
        return existed_in_index or existed_file

    def exists(self, name: str) -> bool:
        safe_name = self._storage.sanitize_name(name)
        index = self._load_index()
        return safe_name in index["voices"] and self._storage.exists(
            METADATA_SUBDIR, self._embedding_filename(safe_name)
        )
