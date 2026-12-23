# TrueNAS SCALE Deployment

The following commands assume SSH access and Dockge or a Docker Compose-capable
shell.

1. Create `/mnt/data/glyaxz/peeler/{secrets,data,backups}`.
2. Copy the repository to a deployment directory.
3. Copy `.env.example` to `.env`.
4. Put the KDBX in a dedicated `vaults` subdirectory of the deployment folder.
5. Set `KEEPASS_DATABASE_HOST_DIR=./vaults` and set
   `KEEPASS_DATABASE_PATH=/vaults/<filename>` with the same filename.
6. Create secret files with `chmod 600`:
   - `secrets/keepass_master_password`
   - `secrets/api_token`
   - `secrets/fingerprint_key`
7. Set host UID/GID values to 3000 as supported by the deployment.
8. Run `docker compose build` and `docker compose up -d`.
9. Verify `http://127.0.0.1:8787/health`.
10. Add a local reverse proxy or SSH tunnel if remote access is required.

## GitHub Actions deployment

After push or merge to `main`, GitHub Actions can test, build and deploy the
immutable SHA-tagged image to TrueNAS through SSH.

Configure these repository or environment secrets:

- `TRUENAS_SSH_HOST`: TrueNAS LAN address.
- `TRUENAS_SSH_PORT`: SSH port, normally `22`.
- `TRUENAS_SSH_USER`: a dedicated deployment account.
- `TRUENAS_SSH_PRIVATE_KEY`: an unencrypted SSH private key authorized on
  that account.
- `TRUENAS_SSH_KNOWN_HOSTS`: output of `ssh-keyscan -p 22 <host>`.
- `TRUENAS_DEPLOY_PATH`: for example
  `/mnt/data/glyaxz/glyaxz/dockers/peeler`.
- `GHCR_USERNAME`: GitHub account name authorized to read the package.
- `GHCR_TOKEN`: a fine-grained or classic token that can read packages.

The deploy account only needs permission to access the repository, Docker
Compose, Docker, and the existing deployment directory. Do not grant it
passwordless sudo unless the deployment itself requires it.

The workflow pulls `origin/main` without resetting local files, so `.env`,
KDBX secrets and ignored secret files remain host-local and are never copied
from GitHub. It deploys `ghcr.io/glyaxz/peeler:sha-<short-sha>` and rolls back
to the previous running image if the health check fails.

The KDBX directory is mounted as a directory, not as a single file, so atomic
replacements made by KeePassXC remain visible to the container. Keep it
separate from the deployment directory to avoid exposing `.env` and secret
files to the application.

Do not expose port 8787 to the LAN or Internet. Do not place the Apple ID
password or recovery codes in `.env`, Docker Compose or Git.
