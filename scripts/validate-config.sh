#!/bin/sh
set -eu

[ -f .env ] || { echo ".env is missing"; exit 1; }
. ./.env

[ -n "${KEEPASS_DATABASE_HOST_PATH:-}" ] || {
  echo "KEEPASS_DATABASE_HOST_PATH is required"
  exit 1
}
[ -f "$KEEPASS_DATABASE_HOST_PATH" ] || {
  echo "KDBX file not found: $KEEPASS_DATABASE_HOST_PATH"
  exit 1
}

for file in secrets/keepass_master_password secrets/api_token secrets/fingerprint_key; do
  [ -f "$file" ] || { echo "Missing secret file: $file"; exit 1; }
done

echo "Configuration files are present"
