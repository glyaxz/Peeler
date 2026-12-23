# Apple Setup

Apple setup is intentionally not implemented in the first release.

Do not place an Apple ID password, 2FA code, recovery code or session token in
the repository or Docker Compose configuration. Interactive authentication,
device trust, recovery and persistent session behavior require a live Apple
account test that this project has not performed.

The future adapter must prove:

- sign-in and two-factor authentication;
- trusted-device and recovery-key status;
- keychain download and decryption;
- create, update and delete operations;
- restart/session persistence;
- x86-64 headless Docker operation;
- conflict and partial-failure recovery.
