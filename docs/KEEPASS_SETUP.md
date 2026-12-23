# KeePassXC Setup

Use a disposable copy of the KDBX during setup and testing.

1. Put the database in the dedicated host directory `KEEPASS_DATABASE_HOST_DIR`
   and mount that directory at `/vaults`.
2. Set `KEEPASS_DATABASE_PATH` to `/vaults/<filename>`, using the same filename
   as the file inside the host directory.
3. Put the master password in `KEEPASS_PASSWORD_HOST_FILE`.
4. Restrict both the secret file and host database permissions.
5. Start the service and call `/api/v1/vaults`.
6. Use `/api/v1/sync/preview` to review the audit state.

The application never passes the master password in a process argument. It
reads it from the mounted secret file and opens the database in memory.

The KDBX secret is the actual master password configured in KeePassXC. It must
not be replaced with a random API token or a generated Docker secret. Set it
locally without echoing it into shell history. Use `getpass` so punctuation,
spaces and shell metacharacters are written literally:

```bash
python3 -c 'from getpass import getpass; from pathlib import Path; p=Path("secrets/keepass_master_password"); p.write_text(getpass("Contraseña maestra KeePassXC: "), encoding="utf-8"); p.chmod(0o600)'
```

The application decodes the secret as UTF-8, ignores an optional UTF-8 BOM,
and removes line-ending characters added by editors. It does not trim spaces
from the password.

Mounting the containing directory rather than the individual KDBX file lets
the container see atomic file replacements performed by KeePassXC. Keep this
directory dedicated to KDBX files; do not mount the whole deployment directory.
