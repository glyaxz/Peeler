# Apple Setup

Peeler can use the pinned `ap` CLI as an optional Apple **read-only** source.
`APPLE_ADAPTER=disabled` remains the default. Apple create, update and delete
operations are not implemented.

## Trust and account safety

The `ap` project is unofficial and has not been live-validated on this TrueNAS
deployment. Its login can enroll a trusted device and join iCloud Keychain.
The escrow recovery step warns that repeated incorrect device passcodes can
permanently destroy that recovery record. Do not use a primary account for the
first test; use an authorized disposable Apple account and follow `ap`'s prompts
yourself. Never put Apple passwords, 2FA codes, device passcodes, recovery codes
or session tokens in chat, `.env`, Docker Compose or logs.

`ap` uses an Anisette provider for Apple machine data. Its upstream default is
an external service. Peeler refuses background Apple sync unless `AP_ANISETTE`
is explicitly set to a trusted HTTPS provider, but an interactive `ap login`
must also be run only after choosing that provider. That provider receives
Anisette machine data; review and trust it before use.

AP session, encrypted vault and fallback master key are stored in the dedicated
`peeler-ap-data` Docker volume. The fallback key is kept in that same volume,
so restrict access to the TrueNAS dataset and protect its backups.

## Opt-in and validation

After an authorized disposable account and a trusted Anisette provider are
ready, set these values in `.env`:

```dotenv
APPLE_ADAPTER=ap
AP_ANISETTE=https://your-trusted-anisette-provider
```

Then authenticate interactively from the TrueNAS shell:

```sh
sudo docker compose exec -it peeler ap login
```

Do not run this until you have selected the test account and provider yourself.
The scheduler runs `ap sync` before each audit scan; this updates AP's local
encrypted snapshot and does not write to Apple. Peeler uses a private exporter
against that encrypted snapshot rather than parsing human-readable output that
contains passwords. If the vault is absent or cannot be decrypted, the scan
fails instead of treating it as empty.

The adapter advertises read support only. Headless operation, authentication
surviving container restart, and Apple data correctness still require live
validation before enabling it for ongoing use. The image contains the pinned AP
source archive and its MIT/LGPL notices under `/usr/share/src/peeler` and
`/usr/share/licenses/peeler`.
