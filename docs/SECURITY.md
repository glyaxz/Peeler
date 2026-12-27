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

## Apple adapter

The optional `ap` integration is read-only and disabled by default. It requires
an explicitly trusted HTTPS `AP_ANISETTE` endpoint before Peeler will sync; do
not rely on `ap`'s external default provider without reviewing it. The AP
session, encrypted vault and fallback key are persisted together in a dedicated
volume, so access to that volume and its backups must be restricted. Never
enable it with a primary account before live validation using a disposable
authorized account. No Apple writes are supported.
