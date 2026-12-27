import asyncio
import logging
import threading
from datetime import UTC, datetime
from uuid import uuid4

import uvicorn

from app.adapters.apple.ap import ApAppleAdapter
from app.adapters.apple.disabled import DisabledAppleAdapter
from app.adapters.base import AppleAdapter
from app.api.app import create_app
from app.adapters.keepass.pykeepass_adapter import PyKeePassAdapter
from app.config.settings import Settings
from app.core.synchronizer import preview_sync
from app.scheduler.sync_scheduler import SyncScheduler
from app.storage.sqlite_store import SQLiteStore


def create_apple_adapter(settings: Settings) -> AppleAdapter:
    if settings.apple_adapter == "disabled":
        return DisabledAppleAdapter()
    if settings.apple_adapter == "ap":
        return ApAppleAdapter(settings.fingerprint_key_file)
    raise ValueError(f"Unsupported APPLE_ADAPTER value: {settings.apple_adapter}")


def main() -> None:
    settings = Settings.from_env()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    store = SQLiteStore(settings.state_db_path)
    apple = create_apple_adapter(settings)
    keepass = PyKeePassAdapter(
        settings.keepass_database_path,
        settings.keepass_password_file,
        "/backups",
        settings.backup_retention_days,
    )
    app = create_app(settings, store, keepass, apple)

    def scheduled_scan() -> None:
        if app.state.running:
            return
        app.state.running = True
        try:
            run_id = str(uuid4())
            now = datetime.now(UTC).isoformat()
            store.record_run(run_id, settings.sync_mode, "running", now)
            if not apple.get_capabilities().read_supported:
                store.finish_run(
                    run_id,
                    "skipped",
                    datetime.now(UTC).isoformat(),
                    "Apple read adapter is disabled; scheduled scan was skipped",
                )
                return

            apple_entries = apple.fetch_entries()
            keepass.unlock()
            entries = keepass.fetch_entries()
            keepass.lock()
            changes = preview_sync(tuple(apple_entries), tuple(entries))
            detail = (
                f"{len(changes.added_to_keepass)} Apple additions, "
                f"{len(changes.conflicts)} conflicts"
            )
            store.finish_run(run_id, "completed", datetime.now(UTC).isoformat(), detail)
        except Exception as error:
            keepass.lock()
            store.finish_run(
                run_id,
                "failed",
                datetime.now(UTC).isoformat(),
                str(error),
            )
        finally:
            keepass.lock()
            app.state.running = False

    scheduler = SyncScheduler(settings.sync_interval, scheduled_scan)

    def run_scheduler() -> None:
        asyncio.run(scheduler.serve())

    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()

    try:
        uvicorn.run(app, host=settings.api_host, port=settings.api_port)
    finally:
        scheduler.stop()


if __name__ == "__main__":
    main()
