# Technical Adapter Research

Audit date: 2026-12-23

This document records the state of the candidate adapters as inspected from their
published source on 2026-12-23. It does not infer Apple compatibility from a
repository description or a successful synthetic test.

## Executive decision

The repository starts in **audit/read-compatible mode**. No Apple write,
bidirectional sync, or automatic Apple deletion capability is enabled.

The `Passwords app` project contains the strongest implementation of an
iCloud Passwords write path, but the source explicitly limits live validation
and the project has not been demonstrated to me as a headless, x86_64 Docker
daemon with a persistent Apple trust session. `Keychain` and `ap` are
not substitutes for that missing proof: one is password-write-incomplete and
one is explicitly read-only.

### Technical decision

1. Design adapters behind separate, capability-reported interfaces.
2. Use a KDBX adapter that preserves the real KDBX file and supports direct
   library operations rather than exposing the master password in process
   arguments.
3. Keep Apple in the unimplemented or read-only adapter until an authorized
   disposable live test proves create, update, delete, session persistence,
   x86_64 headless operation, and recovery behavior.
4. Keep tombstones and conflict approval as mandatory defaults; never enable
   last-write-wins or automatic Apple deletion.

## Project A: Passwords app

Source: https://github.com/alex-mextner/passwords-app

License: MIT (https://github.com/alex-mextner/passwords-app/blob/main/LICENSE)

### Inspected state

- Primary language: Python.
- Declared target: Linux with GNOME Keyring, GTK4/libadwaita, Firefox and
  Chromium. The repository describes a two-way iCloud Keychain sync.
- The repository contains a D-Bus daemon entry point:
  `passwords_app.daemon.main:main`.
- The sync port explicitly provides `upsert` and `delete` operations.
- The iCloud client contains create/update CloudKit save logic and deletion
  moves records into Apple's Recently Deleted state.
- Etags/change tags are checked for conditional writes.
- Local and remote 3-way planning includes create, update, delete, conflict,
  duplicate, tombstone/trash, and restore behavior.
- The project has extensive fake-CloudKit, private-D-Bus, GNOME Keyring,
  headless GNOME Shell, browser and unit tests.

Relevant source:

- Sync contract: https://github.com/alex-mextner/passwords-app/blob/main/src/passwords_app/sync/ports.py
- iCloud write implementation:
  https://github.com/alex-mextner/passwords-app/blob/main/src/passwords_app/sync/remote_icloud.py
- iCloud record save logic:
  https://github.com/alex-mextner/passwords-app/blob/main/src/passwords_app/icloud/keychain/client.py
- Design:
  https://github.com/alex-mextner/passwords-app/blob/main/docs/superpowers/specs/2026-10-10-passwords-app-design.md

### Actual capabilities demonstrated

| Capability | Source evidence | Live proof |
|---|---|---|
| Apple read | iCloud fetch/decryption implementation | Not run in this audit |
| Apple create | `save(..., etag=None)` and record creation code | Synthetic/fake tests only |
| Apple update | etag-conditional save code | Synthetic/fake tests only |
| Apple delete | move to Recently Deleted with conditional tags | Synthetic/fake tests only |
| Incremental sync | local snapshot/etag and sync engine | Synthetic tests |
| Daemon | D-Bus daemon, systemd user-service design | No Docker deployment inspected |

The repository's own development rules require live tests to be opt-in
(`PASSWORDS_APP_LIVE=1`) and state that test agents must not touch the owner's
real account. The live test section in the design is an acceptance requirement,
not evidence that it has passed against Apple.

### Dependencies and runtime constraints

- Python >= 3.13 in packaging metadata, with GTK/PyGObject dependencies.
- D-Bus, GNOME Keyring/Secret Service, gnome-keyring-daemon and a desktop/GNOME
  session are used or assumed.
- The project is designed for a desktop user session and systemd `--user`.
- Container CI exists, but it creates private GNOME/D-Bus test harnesses; that
  is test infrastructure and not proof of an unattended TrueNAS deployment.
- No production Dockerfile or Docker Compose package was found for this
  standalone service.
- CI includes Linux x86-64, but no maintained AMD64/ARM64 image contract was
  found.

### Security and operational risks

- Apple credentials, session material and state are personal secrets.
- The project stores state under `~/.config/passwords-app/` and master/session
  material under Secret Service or a local key.
- Running a GNOME desktop stack inside a server container expands the attack
  surface.
- It is reverse-engineered and unofficial.
- Apple may change protocol behavior or reject a headless/ADI identity.
- The repository itself has no real-account live write evidence suitable for
  claiming this integration is production-ready.

### Issues

GitHub issue search returned a large number of agent/automation issues and
active maintenance tasks. The repository is under active development. It does
not currently provide evidence of a live Apple create/update/delete success
for this Docker use case.

## Project B: Keychain

Source: https://github.com/cameroncooper/keychain

License: MIT for the main Rust project
(https://github.com/cameroncooper/keychain/blob/main/LICENSE).
The anisette helper is separately GPL-2.0-only and Apple's libraries are not
redistributed.

### Inspected state

- Primary language: Rust.
- Target: Linux, with explicit current development on Apple silicon/Asahi.
- Implements Apple sign-in, 2FA, Octagon trust joining, iCloud download,
  CKKS decryption, CLI JSON output, browser filling and local encrypted vault
  storage.
- Advanced Data Protection is claimed and reportedly tested for read/sync on
  an Advanced Data Protection account.
- CLI supports list/search/show/TOTP metadata, not general password writes.
- Password save/update prompts and password write APIs are explicitly marked
  unimplemented.
- A separately gated diagnostic exists for passkey creation. It includes
  explicit live-review instructions and is not a reusable password create,
  update or delete API.

Relevant source:

- README: https://github.com/cameroncooper/keychain/blob/main/README.md
- Status and limitations:
  https://github.com/cameroncooper/keychain/blob/main/browser/README.md
- Live write scope:
  https://github.com/cameroncooper/keychain/blob/main/docs/LIVE-ICLOUD-TEST.md
- Design: https://github.com/cameroncooper/keychain/blob/main/DESIGN.md

### Capabilities

| Capability | State |
|---|---|
| Apple sign-in/2FA/trust join | Implemented; live claims limited to tested hardware/scenarios |
| Read passwords/codes/notes | Implemented and live-tested per project status |
| Incremental sync | Local sync exists; background sync is marked incomplete |
| Apple password create/update/delete | Not implemented |
| Apple passkey create | Diagnostic implementation/gates only; review required |
| CLI JSON | Implemented |
| Persistent encrypted session | Implemented, with documented limits |
| Headless Docker | No production Docker package; no general x86-64 live proof |

### Architecture risks

- Core CLI target is not yet general-Linux tested.
- Apple Silicon, Secure Enclave and fingerprint components are separate from
  the core sync path.
- The mac-anisette helper is a separate GPL-2.0 executable.
- Privileged broker/socket and biometric components are unsuitable to assume
  are Docker-safe.
- Password write is explicitly outside the implemented status.

## Project C: ap

Source: https://github.com/hpidcock/ap

License: MIT for the upstream-derived implementation, with an LGPL-2.0
subtree for the local ADI implementation and Apple libraries downloaded at
runtime.
(https://github.com/hpidcock/ap/blob/main/LICENSE.md)

### Inspected state

- Go CLI for Apple iCloud Keychain.
- Sign-in, 2FA, Octagon trust join, CloudKit fetch and local CKKS decryption.
- Stores an encrypted local vault and persistent session.
- Supports remote anisette-v3 or a local Android ADI implementation.
- Browser native-messaging host and optional sync timer.
- The README explicitly says the project is read-only and changes nothing in
  the Apple account.

Relevant source:

- README: https://github.com/hpidcock/ap/blob/main/README.md
- CLI entry point: https://github.com/hpidcock/ap/blob/main/cmd/ap/main.go

### Capabilities

| Capability | State |
|---|---|
| Apple read | Implemented |
| Apple create | Not implemented |
| Apple update | Not implemented |
| Apple delete | Not implemented |
| Session persistence | Implemented locally |
| Headless CLI | Claimed/no desktop required |
| Docker | No official Docker package |
| Advanced Data Protection | Untested per README |
| Secret storage | Keyring or 0600 key file |

### Docker and x86-64 assessment

The project is a Go binary and could be packageable for x86-64, but it has no
write implementation to reuse. It has no Docker-specific integration in the
repository. Anisette is a protocol-maintenance risk, and remote/local choices
need to be isolated and documented. It is suitable for read-only research or
as a future Apple read adapter only.

## KeePassXC

Official: https://keepassxc.org

Documentation: https://keepassxc.org/docs/

License: GPL-3.0
(https://github.com/keepassxreboot/keepassxc/blob/master/LICENSE.GPL-3)

### CLI assessment

The KeePassXC CLI is a credible read/write layer, but its invocation must
avoid putting secrets on the command line or in logs. Current documented
subcommands include database operations such as `ls`, `show`, `add`, `edit`,
`rm`, `mv`, `merge`, `export` and `import`, subject to the installed version.

Notable limitations:

- Opening a database interactively may block in a headless container.
- Master-password delivery must use a protected file or an inherited secret
  mechanism, never a Docker Compose visible variable or CLI argument.
- CLI output must be parsed and redacted.
- UUIDs and custom attributes are not all exposed equally by every command.
- Attachments and password history need verification against the installed
  KeePassXC/KDBX implementation.
- File locking and concurrent desktop writes need an application-level lock.

The preferred implementation is an isolated Python adapter over a pinned
KDBX library for stable entry UUID access and direct in-process field updates,
with `keepassxc-cli` retained as a health/verification utility. The library
choice must be pinned and tested against a disposable KDBX fixture before
production use.

## Cross-project security conclusions

- No candidate currently provides all of the requested Apple read/write/daemon
  guarantees in a tested Docker package.
- The Apple trust step is interactive and Apple-protocol-sensitive.
- Credentials and recovery material must never be placed in Docker Compose
  variables, logs or SQLite.
- Apple write operations need independent live verification and can only be
  enabled after a disposable account test.
- The KDBX side is implementable locally but must preserve file integrity,
  backup first, verify after save, and lock against concurrent modifications.

## Final status

**Apple bidirectional sync: not proven.**

**Apple read-only adapter: optional `ap` integration added; not live-validated
on this TrueNAS deployment.**

**KeePassXC adapter: implementable and testable with disposable KDBX files.**

**Current implementation decision:** Peeler pins `ap` at commit
`e690795d17446ddabe348f890c130a2280900430` and uses a private exporter against
its encrypted vault; it does not parse `ap show` output. The adapter runs `ap
sync`, explicitly requires a trusted HTTPS `AP_ANISETTE` endpoint, and reports
all Apple writes unsupported. AP login, session persistence, headless operation
and data correctness still need opt-in live validation with a disposable,
authorized account.
