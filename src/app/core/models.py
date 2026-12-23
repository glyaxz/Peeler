from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Credential:
    id: str = ""
    title: str = ""
    username: str = ""
    password: str = ""
    url: str = ""
    notes: str = ""
    totp: str = ""
    custom_fields: dict[str, str] = field(default_factory=dict)
    group: str = ""
    modified_at: datetime | None = None


@dataclass(frozen=True)
class AdapterCapabilities:
    read_supported: bool = False
    create_supported: bool = False
    update_supported: bool = False
    delete_supported: bool = False
    incremental_sync_supported: bool = False
    headless_supported: bool = False


@dataclass(frozen=True)
class ChangeSet:
    added_to_keepass: tuple[Credential, ...] = ()
    changed_in_keepass: tuple[Credential, ...] = ()
    removed_from_keepass: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
