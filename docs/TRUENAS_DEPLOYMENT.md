# TrueNAS SCALE Deployment

The following commands assume SSH access and Dockge or a Docker Compose-capable
shell.

1. Create `/mnt/data/glyaxz/peeler/{secrets,data,backups}`.
2. Copy the repository to a deployment directory.
3. Copy `.env.example` to `.env`.
4. Set `KEEPASS_DATABASE_HOST_PATH` to the host KDBX path.
5. Set `KEEPASS_DATABASE_PATH=/vaults/Javier Personal.kdbx` if the host file is
   mounted at the default path.
6. Create secret files with `chmod 600`:
   - `secrets/keepass_master_password`
   - `secrets/api_token`
   - `secrets/fingerprint_key`
7. Set host UID/GID values to 3000 as supported by the deployment.
8. Run `docker compose build` and `docker compose up -d`.
9. Verify `http://127.0.0.1:8787/health`.
10. Add a local reverse proxy or SSH tunnel if remote access is required.

Do not expose port 8787 to the LAN or Internet. Do not place the Apple ID
password or recovery codes in `.env`, Docker Compose or Git.
