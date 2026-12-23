import sqlite3
from pathlib import Path


class SQLiteStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    detail TEXT
                );
                CREATE TABLE IF NOT EXISTS mappings (
                    internal_id TEXT PRIMARY KEY,
                    apple_id TEXT,
                    keepass_uuid TEXT,
                    fingerprint TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS operations (
                    id TEXT PRIMARY KEY,
                    run_id TEXT,
                    provider TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tombstones (
                    id TEXT PRIMARY KEY,
                    provider TEXT NOT NULL,
                    entry_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def record_run(
        self, run_id: str, mode: str, status: str, started_at: str, detail: str = ""
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO runs (id, mode, status, started_at, detail) VALUES (?, ?, ?, ?, ?)",
                (run_id, mode, status, started_at, detail),
            )

    def finish_run(self, run_id: str, status: str, finished_at: str, detail: str = "") -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE runs SET status = ?, finished_at = ?, detail = ? WHERE id = ?",
                (status, finished_at, detail, run_id),
            )

    def status(self) -> dict[str, object]:
        with self._connect() as connection:
            run = connection.execute(
                "SELECT id, mode, status, started_at, finished_at, detail "
                "FROM runs ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
        if run is None:
            return {"last_run": None}
        return {
            "last_run": {
                "id": run[0],
                "mode": run[1],
                "status": run[2],
                "started_at": run[3],
                "finished_at": run[4],
                "detail": run[5],
            }
        }
