import logging
import uvicorn

from app.api.app import create_app
from app.adapters.keepass.pykeepass_adapter import PyKeePassAdapter
from app.config.settings import Settings
from app.storage.sqlite_store import SQLiteStore


def main() -> None:
    settings = Settings.from_env()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    store = SQLiteStore(settings.state_db_path)
    keepass = PyKeePassAdapter(
        settings.keepass_database_path,
        settings.keepass_password_file,
        "/backups",
    )
    app = create_app(settings, store, keepass)
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)


if __name__ == "__main__":
    main()
