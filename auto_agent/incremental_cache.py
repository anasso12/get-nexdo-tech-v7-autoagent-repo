"""Shared content-hash incremental cache for NEXDO site build and audit passes."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / ".nexdo-cache"


def full_rebuild_requested() -> bool:
    """Return True when caller forces a full cache-bypassing rebuild."""
    return os.getenv("NEXDO_FULL_REBUILD", "").strip().lower() in ("1", "true", "yes")


def text_sha256(text: str) -> str:
    """Return compact hex digest for UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    """Return compact hex digest for a file's raw bytes."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def script_version(*parts: Path | str) -> str:
    """Compute a combined version digest from script files and/or version tokens."""
    h = hashlib.sha256()
    for part in parts:
        if isinstance(part, Path):
            h.update(part.name.encode("utf-8"))
            if part.is_file():
                h.update(file_sha256(part).encode("ascii"))
        else:
            h.update(str(part).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()[:24]


class StageCache:
    """Persistent per-stage JSON cache mapping file keys to input digests + payloads."""

    def __init__(self, name: str, version: str, cache_dir: Path = CACHE_DIR):
        self.name = name
        self.version = version
        self.path = cache_dir / f"{name}.json"
        self.enabled = not full_rebuild_requested()
        self.entries: dict[str, dict[str, Any]] = {}
        self.dirty = False
        if self.enabled and self.path.is_file():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and raw.get("version") == version and isinstance(raw.get("files"), dict):
                    self.entries = raw["files"]
                else:
                    self.dirty = True
            except (OSError, ValueError):
                self.entries = {}
                self.dirty = True

    def match(self, key: str, digest: str) -> tuple[bool, Any]:
        """Return (hit, payload) when enabled and cached digest matches."""
        if not self.enabled:
            return False, None
        rec = self.entries.get(key)
        if not isinstance(rec, dict) or rec.get("d") != digest:
            return False, None
        return True, rec.get("p")

    def update(self, key: str, digest: str, payload: Any = None) -> None:
        """Record an entry's verified digest and optional lightweight payload."""
        if not self.enabled:
            return
        prev = self.entries.get(key)
        new_rec = {"d": digest} if payload is None else {"d": digest, "p": payload}
        if prev != new_rec:
            self.entries[key] = new_rec
            self.dirty = True

    def prune(self, valid_keys: set[str]) -> None:
        """Drop cache entries for deleted files."""
        stale = [k for k in self.entries if k not in valid_keys]
        for k in stale:
            del self.entries[k]
        if stale:
            self.dirty = True

    def save(self) -> None:
        """Atomically persist cache if modified."""
        if not self.enabled or not self.dirty:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps({"version": self.version, "files": self.entries}, ensure_ascii=False, separators=(",", ":"))
        fd, tmp_name = tempfile.mkstemp(prefix=f".{self.name}-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(data)
            os.replace(tmp_name, self.path)
            self.dirty = False
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
