# Architecture

## Boundaries

- Adapters isolate Apple and KeePassXC implementations.
- The synchronizer only consumes normalized `Credential` values.
- SQLite stores runs, mappings and tombstones; it never stores passwords.
- The API returns metadata only.
- Apple writes are blocked until the adapter capability is explicitly true.

## Modes

`SYNC_MODE=audit` is the only supported mode. A scan compares both providers
without applying mutations. While the Apple read adapter is disabled, manual
scan and preview return `503` and record a `skipped` run; the scheduler also
records a skipped run rather than reporting zero changes. Vault listing remains
available for direct KeePass verification.

Bidirectional mode may only be enabled after:

1. A live disposable Apple account test proves create/update/delete.
2. Session persistence is proven after container restart.
3. x86-64 headless execution is proven.
4. Conflicts and tombstones are implemented and tested.

## KDBX writes

KDBX writes use a direct library adapter. Before every write:

1. Copy the KDBX to a backup volume.
2. Restrict the backup to owner-only access.
3. Apply the operation in memory.
4. Save and verify the database can be reopened.
5. Record the operation status.
