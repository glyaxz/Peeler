import json
import subprocess
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.adapters.apple.ap import ApAppleAdapter
from app.adapters.apple.disabled import DisabledAppleAdapter
from app.core.models import AdapterCapabilities
from app.main import create_apple_adapter


def test_ap_adapter_syncs_and_exports_read_only_credentials(tmp_path, monkeypatch) -> None:
    key_file = tmp_path / "fingerprint"
    key_file.write_bytes(b"test-fingerprint-key\n")
    responses = [
        subprocess.CompletedProcess(["ap", "sync"], 0, "Synced 1 credential(s).", ""),
        subprocess.CompletedProcess(
            ["peeler-ap-export"],
            0,
            json.dumps(
                [
                    {
                        "domain": "https://example.com/login",
                        "username": "alice",
                        "password": "do-not-log-this",
                        "title": "Example",
                        "mdat": 1_700_000_000,
                        "notes": "private note",
                        "last_used": 0,
                        "totp": "otpauth://totp/example",
                    }
                ]
            ),
            "",
        ),
    ]
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return responses.pop(0)

    monkeypatch.setenv("AP_ANISETTE", "https://anisette.example")
    monkeypatch.setattr("app.adapters.apple.ap.subprocess.run", fake_run)
    adapter = ApAppleAdapter(
        str(key_file),
        config_home=str(tmp_path / "ap-config"),
    )

    entries = adapter.fetch_entries()

    assert adapter.get_capabilities() == AdapterCapabilities(
        read_supported=True,
        create_supported=False,
        update_supported=False,
        delete_supported=False,
        incremental_sync_supported=False,
        headless_supported=False,
    )
    assert [call[0] for call in calls] == [
        ["ap", "sync"],
        ["peeler-ap-export"],
    ]
    assert all(call[1]["capture_output"] for call in calls)
    assert all(call[1]["env"]["XDG_CONFIG_HOME"] == str(tmp_path / "ap-config") for call in calls)
    assert entries[0].id.startswith("apple:")
    assert entries[0].title == "Example"
    assert entries[0].url == "https://example.com/login"
    assert entries[0].username == "alice"
    assert entries[0].password == "do-not-log-this"
    assert entries[0].notes == "private note"
    assert entries[0].totp == "otpauth://totp/example"
    assert entries[0].modified_at == datetime.fromtimestamp(1_700_000_000, UTC)


def test_ap_adapter_requires_explicit_https_anisette_provider(tmp_path, monkeypatch) -> None:
    key_file = tmp_path / "fingerprint"
    key_file.write_bytes(b"test-key")
    calls = []
    monkeypatch.delenv("AP_ANISETTE", raising=False)
    monkeypatch.setattr(
        "app.adapters.apple.ap.subprocess.run",
        lambda *args, **kwargs: calls.append(args),
    )
    adapter = ApAppleAdapter(str(key_file), config_home=str(tmp_path / "ap-config"))

    with pytest.raises(RuntimeError, match="AP_ANISETTE"):
        adapter.fetch_entries()

    assert calls == []


def test_ap_adapter_does_not_expose_command_output_on_failure(tmp_path, monkeypatch) -> None:
    key_file = tmp_path / "fingerprint"
    key_file.write_bytes(b"test-key")
    monkeypatch.setenv("AP_ANISETTE", "https://anisette.example")
    monkeypatch.setattr(
        "app.adapters.apple.ap.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args[0],
            1,
            "",
            "secret Apple account details",
        ),
    )
    adapter = ApAppleAdapter(str(key_file), config_home=str(tmp_path / "ap-config"))

    with pytest.raises(RuntimeError, match="exit code 1") as error:
        adapter.fetch_entries()

    assert "secret Apple account details" not in str(error.value)


def test_ap_adapter_rejects_duplicate_stable_identities(tmp_path, monkeypatch) -> None:
    key_file = tmp_path / "fingerprint"
    key_file.write_bytes(b"test-key")
    credential = {
        "domain": "example.com",
        "username": "alice",
        "password": "one",
        "title": "Example",
        "mdat": 0,
        "notes": "",
        "last_used": 0,
        "totp": "",
    }
    responses = [
        subprocess.CompletedProcess(["ap", "sync"], 0, "", ""),
        subprocess.CompletedProcess(
            ["peeler-ap-export"],
            0,
            json.dumps([credential, {**credential, "password": "two"}]),
            "",
        ),
    ]
    monkeypatch.setenv("AP_ANISETTE", "https://anisette.example")
    monkeypatch.setattr(
        "app.adapters.apple.ap.subprocess.run",
        lambda *args, **kwargs: responses.pop(0),
    )
    adapter = ApAppleAdapter(str(key_file), config_home=str(tmp_path / "ap-config"))

    with pytest.raises(RuntimeError, match="duplicate stable"):
        adapter.fetch_entries()


def test_apple_adapter_factory_selects_ap_or_disabled() -> None:
    disabled = create_apple_adapter(SimpleNamespace(apple_adapter="disabled"))
    ap = create_apple_adapter(
        SimpleNamespace(apple_adapter="ap", fingerprint_key_file="/run/secrets/fingerprint_key")
    )

    assert isinstance(disabled, DisabledAppleAdapter)
    assert isinstance(ap, ApAppleAdapter)


def test_apple_adapter_factory_rejects_unknown_adapter() -> None:
    with pytest.raises(ValueError, match="Unsupported APPLE_ADAPTER"):
        create_apple_adapter(SimpleNamespace(apple_adapter="not-an-adapter"))


def test_ap_adapter_rejects_boolean_modification_time() -> None:
    with pytest.raises(RuntimeError, match="modification time has an invalid type"):
        ApAppleAdapter._modified_at(False)
