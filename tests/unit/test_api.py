from fastapi.testclient import TestClient

from app.api.app import create_app
from app.config.settings import Settings
from app.storage.sqlite_store import SQLiteStore
from app.adapters.keepass.pykeepass_adapter import PyKeePassAdapter


def test_api_requires_token(tmp_path) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("test-token", encoding="utf-8")
    password_file = tmp_path / "password"
    password_file.write_text("test-password", encoding="utf-8")
    database_file = tmp_path / "fixture.kdbx"
    from pykeepass import create_database

    create_database(str(database_file), password="test-password")
    settings = Settings(
        tz="Europe/Madrid",
        sync_interval=1800,
        keepass_database_path=str(database_file),
        keepass_password_file=str(password_file),
        apple_adapter="disabled",
        sync_mode="audit",
        api_host="127.0.0.1",
        api_port=8787,
        api_token_file=str(token_file),
        log_level="INFO",
        backup_retention_days=30,
        state_db_path=str(tmp_path / "state.sqlite"),
        fingerprint_key_file=str(tmp_path / "fingerprint"),
    )
    keepass = PyKeePassAdapter(
        str(database_file),
        str(password_file),
        str(tmp_path / "backups"),
    )
    client = TestClient(create_app(settings, SQLiteStore(str(tmp_path / "state.sqlite")), keepass))

    unauthenticated = client.get("/api/v1/status")
    authenticated = client.get(
        "/api/v1/status",
        headers={"Authorization": "Bearer test-token"},
    )
    assert unauthenticated.status_code == 401
    assert authenticated.status_code == 200


def test_scan_is_skipped_when_apple_adapter_is_disabled(tmp_path) -> None:
    from pykeepass import create_database

    token_file = tmp_path / "token"
    token_file.write_text("test-token", encoding="utf-8")
    password_file = tmp_path / "password"
    password_file.write_text("test-password", encoding="utf-8")
    database_file = tmp_path / "fixture.kdbx"
    create_database(str(database_file), password="test-password")
    store = SQLiteStore(str(tmp_path / "state.sqlite"))
    settings = Settings(
        tz="Europe/Madrid",
        sync_interval=1800,
        keepass_database_path=str(database_file),
        keepass_password_file=str(password_file),
        apple_adapter="disabled",
        sync_mode="audit",
        api_host="127.0.0.1",
        api_port=8787,
        api_token_file=str(token_file),
        log_level="INFO",
        backup_retention_days=30,
        state_db_path=str(tmp_path / "state.sqlite"),
        fingerprint_key_file=str(tmp_path / "fingerprint"),
    )
    keepass = PyKeePassAdapter(
        str(database_file),
        str(password_file),
        str(tmp_path / "backups"),
    )
    client = TestClient(create_app(settings, store, keepass))

    response = client.post(
        "/api/v1/sync/scan",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Apple read adapter is disabled; scan was not performed"
    assert store.status()["last_run"]["status"] == "skipped"
