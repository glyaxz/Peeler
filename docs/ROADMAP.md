# Roadmap

## Version 0.1

- Audit/read-compatible architecture
- Real KDBX read/create/update/delete adapter
- Backup before write
- SQLite metadata
- Protected REST API
- Docker Compose package
- Directory-based KDBX mount to observe KeePassXC atomic saves

## Next milestone

- Validate the optional, read-only `ap` adapter with an explicitly authorized
  disposable test account, then verify headless operation and session
  persistence after container restart. Until it is explicitly enabled, scans
  remain marked skipped.

## Later

- Bidirectional approved operations
- Tombstone and conflict resolution UI
- MCP interface
- KDBX attachment/history/merge verification
