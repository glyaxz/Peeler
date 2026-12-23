# KeePassXC Setup

Use a disposable copy of the KDBX during setup and testing.

1. Mount the database at `KEEPASS_DATABASE_PATH`.
2. Put the master password in `KEEPASS_PASSWORD_HOST_FILE`.
3. Restrict both the secret file and host database permissions.
4. Start the service and call `/api/v1/vaults`.
5. Use `/api/v1/sync/preview` to review the audit state.

The application never passes the master password in a process argument. It
reads it from the mounted secret file and opens the database in memory.
