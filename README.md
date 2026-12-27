# Peeler

Peeler is an audit-first Apple Passwords and KeePassXC synchronization project.
The first release provides a safe KeePassXC/KDBX adapter, metadata-only SQLite
storage, conflict-aware scan logic, a protected REST API, scheduler, and Docker
packaging.

> [!IMPORTANT]
> Apple Passwords bidirectional writes are **not enabled**. The research audit
> found write code in one candidate, but no live, headless, x86-64 Docker
> create/update/delete proof. Do not interpret an Apple read adapter or this
> repository as a bidirectional integration.

## Status

- KeePassXC: supported through a pinned `pykeepass` library adapter.
- Apple: optional, read-only `ap` adapter; disabled until explicitly configured
  and validated with an authorized disposable test account. Apple writes remain
  unsupported.
- Sync: audit/preview engine with conflict detection and no automatic writes;
  scans are explicitly skipped while the Apple adapter is disabled.
- API: authenticated status, capabilities, vault, scan and preview endpoints.
- Scheduler: configurable 30-minute default with overlap lock.

See [docs/RESEARCH.md](docs/RESEARCH.md) for the source audit.
