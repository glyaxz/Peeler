from __future__ import annotations

import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from pykeepass import PyKeePass
from pykeepass.entry import Entry
from pykeepass.group import Group

from app.adapters.base import KeepassAdapter
from app.core.models import Credential


class PyKeePassAdapter(KeepassAdapter):
    def __init__(self, database_path: str, password_file: str, backup_dir: str) -> None:
        self.database_path = Path(database_path)
        self.password_file = Path(password_file)
        self.backup_dir = Path(backup_dir)
        self._database: PyKeePass | None = None

    def unlock(self) -> None:
        if not self.database_path.is_file():
            raise FileNotFoundError(f"KDBX database not found: {self.database_path}")
        if not self.password_file.is_file():
            raise FileNotFoundError(f"KeePass password file not found: {self.password_file}")
        password = self.password_file.read_text(encoding="utf-8").rstrip("\r\n")
        if not password:
            raise ValueError("KeePass master password is empty")
        self._database = PyKeePass(str(self.database_path), password=password)

    def lock(self) -> None:
        self._database = None

    def _require_database(self) -> PyKeePass:
        if self._database is None:
            raise RuntimeError("KDBX database is locked")
        return self._database

    @staticmethod
    def _entry_to_model(entry: Entry) -> Credential:
        custom = {
            str(name): str(value) for name, value in getattr(entry, "custom_properties", {}).items()
        }
        return Credential(
            id=str(entry.uuid),
            title=entry.title or "",
            username=entry.username or "",
            password=entry.password or "",
            url=entry.url or "",
            notes=entry.notes or "",
            totp=getattr(entry, "otp", "") or "",
            custom_fields=custom,
            group=entry.group.path if entry.group else "",
            modified_at=getattr(entry, "mtime", None),
        )

    def fetch_entries(self) -> tuple[Credential, ...]:
        database = self._require_database()
        entries = [self._entry_to_model(entry) for entry in database.entries if entry.uuid]
        return tuple(entries)

    def get_entry(self, entry_id: str) -> Credential | None:
        database = self._require_database()
        entry = database.find_entries(uuid=UUID(entry_id), first=True)
        return self._entry_to_model(entry) if entry else None

    def _group(self, database: PyKeePass, path: str) -> Group:
        if not path:
            return database.root_group
        group = database.find_groups(name=path, first=True)
        if group:
            return group
        return database.add_group(database.root_group, path)

    def create_entry(self, entry: Credential) -> Credential:
        database = self._require_database()
        backup_path = self.backup()
        try:
            group = self._group(database, entry.group)
            created = database.add_entry(
                group,
                entry.title,
                entry.username,
                entry.password,
                entry.url,
                entry.notes,
            )
            if entry.totp:
                created.set_otp(entry.totp)
            for name, value in entry.custom_fields.items():
                created.set_custom_property(name, value)
            database.save()
        except Exception:
            shutil.copy2(backup_path, self.database_path)
            raise
        return self._entry_to_model(created)

    def update_entry(self, entry_id: str, entry: Credential) -> Credential:
        database = self._require_database()
        backup_path = self.backup()
        try:
            existing = database.find_entries(uuid=UUID(entry_id), first=True)
            if existing is None:
                raise KeyError(f"KDBX entry not found: {entry_id}")
            existing.title = entry.title
            existing.username = entry.username
            existing.password = entry.password
            existing.url = entry.url
            existing.notes = entry.notes
            if entry.totp:
                existing.set_otp(entry.totp)
            for name, value in entry.custom_fields.items():
                existing.set_custom_property(name, value)
            database.save()
        except Exception:
            shutil.copy2(backup_path, self.database_path)
            raise
        return self._entry_to_model(existing)

    def delete_entry(self, entry_id: str) -> None:
        database = self._require_database()
        backup_path = self.backup()
        try:
            existing = database.find_entries(uuid=UUID(entry_id), first=True)
            if existing is None:
                return
            existing.delete()
            database.save()
        except Exception:
            shutil.copy2(backup_path, self.database_path)
            raise

    def backup(self) -> str:
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        destination = self.backup_dir / f"{self.database_path.name}.{stamp}.bak"
        shutil.copy2(self.database_path, destination)
        os.chmod(destination, 0o600)
        return str(destination)

    def health_check(self) -> dict[str, str]:
        exists = self.database_path.is_file()
        return {
            "status": "ok" if exists else "missing",
            "database": str(self.database_path),
        }
