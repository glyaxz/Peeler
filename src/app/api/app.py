from __future__ import annotations

import hmac
import secrets
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.adapters.keepass.pykeepass_adapter import PyKeePassAdapter
from app.config.settings import Settings, read_secret
from app.core.synchronizer import preview_sync
from app.storage.sqlite_store import SQLiteStore

security = HTTPBearer(auto_error=False)


def create_app(settings: Settings, store: SQLiteStore, keepass: PyKeePassAdapter) -> FastAPI:
    app = FastAPI(
        title="Peeler",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.store = store
    app.state.keepass = keepass
    app.state.running = False

    def require_api_token(
        credentials: HTTPAuthorizationCredentials | None = Depends(security),
    ) -> None:
        configured = read_secret(settings.api_token_file)
        if not configured:
            raise HTTPException(status_code=503, detail="API authentication is not configured")
        supplied = credentials.credentials if credentials else ""
        if not hmac.compare_digest(
            secrets.token_urlsafe(0) + supplied, secrets.token_urlsafe(0) + configured
        ):
            raise HTTPException(status_code=401, detail="Unauthorized")

    @app.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "keepass": keepass.health_check(),
            "running": app.state.running,
        }

    @app.get("/api/v1/status", dependencies=[Depends(require_api_token)])
    def status() -> dict[str, object]:
        return {
            "mode": settings.sync_mode,
            "interval": settings.sync_interval,
            "running": app.state.running,
            "storage": store.status(),
        }

    @app.get("/api/v1/capabilities", dependencies=[Depends(require_api_token)])
    def capabilities() -> dict[str, object]:
        return {
            "apple": {
                "read_supported": False,
                "create_supported": False,
                "update_supported": False,
                "delete_supported": False,
                "incremental_sync_supported": False,
                "headless_supported": False,
            },
            "keepass": {
                "read_supported": True,
                "create_supported": True,
                "update_supported": True,
                "delete_supported": True,
                "backup_supported": True,
                "headless_supported": True,
            },
        }

    @app.get("/api/v1/vaults", dependencies=[Depends(require_api_token)])
    def vaults() -> dict[str, object]:
        try:
            keepass.unlock()
            entries = keepass.fetch_entries()
            keepass.lock()
            return {
                "keepass": {
                    "entry_count": len(entries),
                    "entries": [
                        {
                            "id": entry.id,
                            "title": entry.title,
                            "username": entry.username,
                            "url": entry.url,
                            "group": entry.group,
                        }
                        for entry in entries
                    ],
                },
                "apple": {"entry_count": None, "available": False},
            }
        except Exception as error:
            keepass.lock()
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.post("/api/v1/sync/scan", dependencies=[Depends(require_api_token)])
    def scan() -> dict[str, object]:
        run_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        store.record_run(run_id, settings.sync_mode, "running", now)
        try:
            keepass.unlock()
            entries = keepass.fetch_entries()
            keepass.lock()
            changes = preview_sync((), tuple(entries))
            detail = f"{len(changes.added_to_keepass)} Apple additions, {len(changes.conflicts)} conflicts"
            store.finish_run(run_id, "completed", datetime.now(UTC).isoformat(), detail)
            return {
                "id": run_id,
                "status": "completed",
                "changes": {
                    "added_to_keepass": len(changes.added_to_keepass),
                    "changed_in_keepass": len(changes.changed_in_keepass),
                    "removed_from_keepass": len(changes.removed_from_keepass),
                    "conflicts": len(changes.conflicts),
                },
            }
        except Exception as error:
            keepass.lock()
            store.finish_run(run_id, "failed", datetime.now(UTC).isoformat(), str(error))
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.post("/api/v1/sync/preview", dependencies=[Depends(require_api_token)])
    def preview() -> dict[str, object]:
        return scan()

    @app.post("/api/v1/sync/run", dependencies=[Depends(require_api_token)])
    def run_sync(request: Request) -> dict[str, object]:
        if app.state.running:
            raise HTTPException(status_code=409, detail="A synchronization is already running")
        app.state.running = True
        try:
            if settings.sync_mode != "audit":
                raise HTTPException(
                    status_code=409,
                    detail="Only audit mode is enabled until Apple writes are live-proven",
                )
            return scan()
        finally:
            app.state.running = False

    @app.get("/api/v1/sync/status", dependencies=[Depends(require_api_token)])
    def sync_status() -> dict[str, object]:
        return store.status()

    @app.get("/api/v1/sync/history", dependencies=[Depends(require_api_token)])
    def sync_history() -> dict[str, object]:
        return store.status()

    @app.get("/api/v1/sync/changes", dependencies=[Depends(require_api_token)])
    def sync_changes() -> dict[str, object]:
        return {"changes": []}

    @app.get("/api/v1/sync/conflicts", dependencies=[Depends(require_api_token)])
    def sync_conflicts() -> dict[str, object]:
        return {"conflicts": []}

    return app
