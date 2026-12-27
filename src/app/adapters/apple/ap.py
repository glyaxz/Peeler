from __future__ import annotations

import hashlib
import hmac
import json
import math
import os

# Commands use fixed executable arguments and never invoke a shell.
import subprocess  # nosec B404
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from app.adapters.base import AppleAdapter
from app.core.models import AdapterCapabilities, Credential
from app.core.normalizer import normalize_url


class ApAppleAdapter(AppleAdapter):
    def __init__(
        self,
        fingerprint_key_file: str,
        config_home: str = "/apple-config",
        ap_command: str = "ap",
        export_command: str = "peeler-ap-export",
        timeout_seconds: int = 180,
    ) -> None:
        self.fingerprint_key_file = Path(fingerprint_key_file)
        self.config_home = str(config_home)
        self.ap_command = ap_command
        self.export_command = export_command
        self.timeout_seconds = timeout_seconds

    def get_capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            read_supported=True,
            create_supported=False,
            update_supported=False,
            delete_supported=False,
            incremental_sync_supported=False,
            headless_supported=False,
        )

    def health_check(self) -> dict[str, str]:
        vault_file = Path(self.config_home) / "ap" / "vault.enc"
        ready = vault_file.is_file()
        return {
            "status": "ok" if ready else "not_ready",
            "reason": "AP vault is present" if ready else "AP vault is not initialized",
        }

    def fetch_entries(self) -> tuple[Credential, ...]:
        provider = os.getenv("AP_ANISETTE", "").strip()
        parsed_provider = urlsplit(provider)
        if parsed_provider.scheme != "https" or not parsed_provider.netloc:
            raise RuntimeError(
                "Set AP_ANISETTE to an explicitly trusted HTTPS provider before Apple sync"
            )

        key = self._read_fingerprint_key()
        environment = self._command_environment(provider)
        self._run_command(
            [self.ap_command, "sync"],
            environment,
            "AP synchronization",
        )
        exported = self._run_command(
            [self.export_command],
            environment,
            "AP vault export",
        )
        try:
            records = json.loads(exported)
        except json.JSONDecodeError:
            raise RuntimeError("AP vault export was not valid JSON") from None
        if not isinstance(records, list):
            raise RuntimeError("AP vault export had an invalid structure")

        entries = tuple(self._entry_from_record(record, key) for record in records)
        identities = [entry.id for entry in entries]
        if len(identities) != len(set(identities)):
            raise RuntimeError("AP vault contains duplicate stable login identities")
        return entries

    def _read_fingerprint_key(self) -> bytes:
        try:
            key = self.fingerprint_key_file.read_bytes().rstrip(b"\r\n")
        except OSError:
            raise RuntimeError("Peeler fingerprint key is unavailable") from None
        if not key:
            raise RuntimeError("Peeler fingerprint key is empty")
        return key

    def _command_environment(self, provider: str) -> dict[str, str]:
        return {
            "PATH": os.getenv("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": os.getenv("HOME", "/home/peeler"),
            "XDG_CONFIG_HOME": self.config_home,
            "AP_NO_KEYRING": "1",
            "AP_ANISETTE": provider,
        }

    def _run_command(
        self,
        command: list[str],
        environment: dict[str, str],
        action: str,
    ) -> str:
        try:
            # Call sites provide fixed adapter commands; shell execution stays disabled.
            result = subprocess.run(  # nosec B603
                command,
                capture_output=True,
                check=False,
                env=environment,
                text=True,
                timeout=self.timeout_seconds,
            )
        except FileNotFoundError:
            raise RuntimeError(f"{action} executable is unavailable") from None
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"{action} timed out") from None
        if result.returncode:
            raise RuntimeError(f"{action} failed (exit code {result.returncode})")
        return result.stdout

    @classmethod
    def _entry_from_record(cls, record: object, key: bytes) -> Credential:
        if not isinstance(record, dict):
            raise RuntimeError("AP vault export contains an invalid credential")
        domain = cls._string_field(record, "domain")
        username = cls._string_field(record, "username")
        title = cls._string_field(record, "title")
        password = cls._string_field(record, "password")
        notes = cls._string_field(record, "notes")
        totp = cls._string_field(record, "totp")

        normalized_domain = normalize_url(domain)
        identity = "\0".join(
            (
                normalized_domain.casefold(),
                username.strip().casefold(),
                title.strip().casefold(),
            )
        )
        if not identity.replace("\0", ""):
            raise RuntimeError("AP vault credential lacks stable identity fields")
        entry_id = (
            "apple:"
            + hmac.new(
                key,
                b"peeler:ap-identity:v1\0" + identity.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
        )

        modified_at = cls._modified_at(record.get("mdat"))
        return Credential(
            id=entry_id,
            title=title or domain,
            username=username,
            password=password,
            url=domain,
            notes=notes,
            totp=totp,
            group="Apple Passwords",
            modified_at=modified_at,
        )

    @staticmethod
    def _string_field(record: dict[str, object], name: str) -> str:
        value = record.get(name, "")
        if not isinstance(value, str):
            raise RuntimeError(f"AP vault credential field {name} has an invalid type")
        return value

    @staticmethod
    def _modified_at(value: object) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise RuntimeError("AP vault credential modification time has an invalid type")
        if value == 0:
            return None
        if not math.isfinite(value):
            raise RuntimeError("AP vault credential modification time is invalid")
        try:
            return datetime.fromtimestamp(value, UTC)
        except (OverflowError, OSError, ValueError):
            raise RuntimeError("AP vault credential modification time is invalid") from None
