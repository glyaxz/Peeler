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

- Select and implement a read-only Apple adapter, then validate it using an
  explicitly authorized test account and verify session persistence after
  container restart. Until then, scans remain marked skipped.

## Later

- Bidirectional approved operations
- Tombstone and conflict resolution UI
- MCP interface
- KDBX attachment/history/merge verification
