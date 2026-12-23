from dataclasses import dataclass
import os
from pathlib import Path


def read_secret(path: str, default: str = "") -> str:
    secret_path = Path(path)
    if secret_path.is_file():
        return secret_path.read_text(encoding="utf-8").rstrip("\r\n")
    return default


@dataclass(frozen=True)
class Settings:
    tz: str
    sync_interval: int
    keepass_database_path: str
    keepass_password_file: str
    apple_adapter: str
    sync_mode: str
    api_host: str
    api_port: int
    api_token_file: str
    log_level: str
    backup_retention_days: int
    state_db_path: str
    fingerprint_key_file: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            tz=os.getenv("TZ", "Europe/Madrid"),
            sync_interval=int(os.getenv("SYNC_INTERVAL", "1800")),
            keepass_database_path=os.getenv(
                "KEEPASS_DATABASE_PATH",
                "/vaults/Javier Personal.kdbx",
            ),
            keepass_password_file=os.getenv(
                "KEEPASS_PASSWORD_FILE",
                "/run/secrets/keepass_master_password",
            ),
            apple_adapter=os.getenv("APPLE_ADAPTER", "disabled"),
            sync_mode=os.getenv("SYNC_MODE", "audit"),
            api_host=os.getenv("API_HOST", "127.0.0.1"),
            api_port=int(os.getenv("API_PORT", "8787")),
            api_token_file=os.getenv("API_TOKEN_FILE", "/run/secrets/api_token"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            backup_retention_days=int(os.getenv("BACKUP_RETENTION_DAYS", "30")),
            state_db_path=os.getenv("STATE_DB_PATH", "/data/peeler.sqlite3"),
            fingerprint_key_file=os.getenv(
                "FINGERPRINT_KEY_FILE",
                "/run/secrets/fingerprint_key",
            ),
        )
