from pathlib import Path

from pykeepass import create_database

from app.adapters.keepass.pykeepass_adapter import PyKeePassAdapter
from app.core.models import Credential


def _fixture(tmp_path: Path) -> tuple[PyKeePassAdapter, Path, Path]:
    database_path = tmp_path / "fixture.kdbx"
    password_file = tmp_path / "password"
    backup_dir = tmp_path / "backups"
    password_file.write_text("test-password\n", encoding="utf-8")
    create_database(str(database_path), password="test-password")
    adapter = PyKeePassAdapter(
        str(database_path),
        str(password_file),
        str(backup_dir),
        backup_retention_days=30,
    )
    return adapter, database_path, backup_dir


def test_create_update_delete_with_real_kdbx(tmp_path: Path) -> None:
    adapter, _, backup_dir = _fixture(tmp_path)
    adapter.unlock()

    created = adapter.create_entry(
        Credential(
            title="Example",
            username="user",
            password="secret",
            url="https://example.com",
            notes="fixture only",
            totp="otpauth://totp/example",
            custom_fields={"environment": "test"},
            group="Internet",
        )
    )

    assert created.id
    assert adapter.get_entry(created.id) is not None
    assert len(list(backup_dir.iterdir())) == 1

    updated = adapter.update_entry(
        created.id,
        Credential(
            id=created.id,
            title="Updated",
            username="other",
            password="new-secret",
            url="https://example.org",
            custom_fields={"environment": "prod"},
            group="Internet",
        ),
    )
    assert updated.title == "Updated"
    assert updated.custom_fields == {"environment": "prod"}

    adapter.delete_entry(created.id)
    assert adapter.get_entry(created.id) is None
    adapter.lock()


def test_unlock_rejects_symlink_database(tmp_path: Path) -> None:
    adapter, database_path, _ = _fixture(tmp_path)
    target = tmp_path / "target.kdbx"
    target.write_bytes(database_path.read_bytes())
    database_path.unlink()
    database_path.symlink_to(target)

    try:
        adapter.unlock()
        raise AssertionError("symlink database was accepted")
    except ValueError as error:
        assert "Symlinks" in str(error)


def test_unlock_accepts_utf8_bom_and_crlf_without_trimming_password_spaces(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "fixture.kdbx"
    password_file = tmp_path / "password"
    password = " password with surrounding spaces "
    password_file.write_bytes(b"\xef\xbb\xbf" + password.encode("utf-8") + b"\r\n")
    create_database(str(database_path), password=password)
    adapter = PyKeePassAdapter(
        str(database_path),
        str(password_file),
        str(tmp_path / "backups"),
    )

    adapter.unlock()

    assert adapter.fetch_entries() == ()
