"""Filesystem boundary for MeCultivate saves.

The core codec owns the schema; this module owns paths and atomic replacement.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from core.mecultivate.savegame import SaveGameError, SaveVersionError, decode_state, encode_state


MAX_SAVE_BYTES = 16 * 1024 * 1024


def default_save_path() -> Path:
    local = os.environ.get("LOCALAPPDATA", "").strip()
    root = Path(local) if local else Path.home() / ".mecultivate"
    return root / "MeCultivate" / "save-v1.json"


class SaveStore:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_save_path()
        self.backup_path = self.path.with_suffix(self.path.suffix + ".bak")

    @property
    def exists(self) -> bool:
        return self.path.is_file() or self.backup_path.is_file()

    def save(self, state) -> int:
        payload = encode_state(state)
        data = (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True,
                           allow_nan=False)
                + "\n").encode("utf-8")
        if len(data) > MAX_SAVE_BYTES:
            raise SaveGameError("Сохранение превышает допустимый размер.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            mode="wb", prefix=self.path.name + ".", suffix=".tmp",
            dir=self.path.parent, delete=False)
        temporary = Path(handle.name)
        try:
            with handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            if self.path.is_file():
                try:
                    self._load_path(self.path)
                except (OSError, UnicodeError, json.JSONDecodeError, SaveGameError):
                    # Never replace the last known-good backup with a corrupt
                    # primary file merely because the player saves again.
                    pass
                else:
                    self._backup_current()
            os.replace(temporary, self.path)
        finally:
            if temporary.exists():
                temporary.unlink()
        return len(data)

    def _backup_current(self) -> None:
        """Replace the backup atomically too; an interrupted copy is not good."""
        handle = tempfile.NamedTemporaryFile(
            mode="wb", prefix=self.backup_path.name + ".", suffix=".tmp",
            dir=self.path.parent, delete=False)
        temporary = Path(handle.name)
        handle.close()
        try:
            shutil.copy2(self.path, temporary)
            with temporary.open("r+b") as stream:
                os.fsync(stream.fileno())
            os.replace(temporary, self.backup_path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def load(self):
        try:
            return self._load_path(self.path), False
        except SaveVersionError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, SaveGameError) as primary:
            if not self.backup_path.is_file():
                raise SaveGameError("Сохранение не удалось прочитать.") from primary
            try:
                return self._load_path(self.backup_path), True
            except SaveVersionError:
                raise
            except (OSError, UnicodeError, json.JSONDecodeError, SaveGameError) as backup:
                raise SaveGameError("Основное и резервное сохранения повреждены.") from backup

    def _load_path(self, path: Path):
        size = path.stat().st_size
        if size <= 0 or size > MAX_SAVE_BYTES:
            raise SaveGameError("Файл сохранения имеет недопустимый размер.")
        payload = json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=lambda value: (_ for _ in ()).throw(
                SaveGameError(f"Недопустимое число в сохранении: {value}.")))
        return decode_state(payload)
