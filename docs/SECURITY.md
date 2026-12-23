# Security

## Secret handling

- The KDBX master password is read from a mounted secret file.
- The API token is read from a mounted secret file.
- HMAC fingerprints use a separate mounted key.
- Secrets are never accepted from environment variables by the application.
- SQLite contains no credentials or password fingerprints.

## Container

The container runs as UID/GID 3000, drops Linux capabilities, disables privilege
escalation, uses a read-only root filesystem, and exposes only loopback by
default.

The KDBX mount and state/backups are separate volumes. External services cannot
read Docker secrets directly.

## Logging

Logs must contain entry UUIDs and operation codes, not passwords, 2FA codes,
tokens, notes or Apple account identifiers.
