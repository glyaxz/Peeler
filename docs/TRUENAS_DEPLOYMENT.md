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

## GitHub Actions CI and manual image deployment

On every push or merge to `main`, GitHub Actions runs linting, formatting and
tests, then publishes `ghcr.io/glyaxz/peeler` with an immutable
`sha-<12-character-commit>` tag and the `latest` tag. The workflow does not SSH
to TrueNAS or deploy the image; deployment is performed manually from TrueNAS.
No TrueNAS SSH secrets or self-hosted GitHub runner are required by this workflow.

After a successful image-publish job, update the deployment from a TrueNAS shell:

```sh
cd /mnt/data/glyaxz/glyaxz/dockers/peeler
git pull --ff-only origin main
```

For a private GHCR package, authenticate with a GitHub token that has
`read:packages`. Keep the token out of Git and `.env`; provide it through a
secure shell environment:

```sh
printf '%s' "$GHCR_TOKEN" | docker login ghcr.io -u "$GHCR_USERNAME" --password-stdin
```

Choose the immutable `sha-<12-character-commit>` tag from the successful
Actions run or the GHCR package, then deploy it:

```sh
sh scripts/deploy-truenas.sh sha-<12-character-commit>
```

The script pulls that exact image, checks container health, and restores the
previous image if the health check fails. It logs out of GHCR when it exits.

The KDBX directory is mounted as a directory, not as a single file, so atomic
replacements made by KeePassXC remain visible to the container. Keep it
separate from the deployment directory to avoid exposing `.env` and secret
files to the application.

Do not expose port 8787 to the LAN or Internet. Do not place the Apple ID
password or recovery codes in `.env`, Docker Compose or Git.
