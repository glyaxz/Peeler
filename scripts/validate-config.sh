#!/bin/sh
set -eu

[ -f .env ] || { echo ".env is missing"; exit 1; }
. ./.env

[ -n "${KEEPASS_DATABASE_HOST_DIR:-}" ] || {
  echo "KEEPASS_DATABASE_HOST_DIR is required"
  exit 1
}
[ -d "$KEEPASS_DATABASE_HOST_DIR" ] || {
  echo "KDBX directory not found: $KEEPASS_DATABASE_HOST_DIR"
  exit 1
}
[ -n "${KEEPASS_DATABASE_PATH:-}" ] || {
  echo "KEEPASS_DATABASE_PATH is required"
  exit 1
}
case "$KEEPASS_DATABASE_PATH" in
  /vaults/*) ;;
  *)
    echo "KEEPASS_DATABASE_PATH must be inside /vaults"
    exit 1
    ;;
esac
KEEPASS_DATABASE_NAME=${KEEPASS_DATABASE_PATH##*/}
[ -f "$KEEPASS_DATABASE_HOST_DIR/$KEEPASS_DATABASE_NAME" ] || {
  echo "KDBX file not found: $KEEPASS_DATABASE_HOST_DIR/$KEEPASS_DATABASE_NAME"
  exit 1
}

for file in secrets/keepass_master_password secrets/api_token secrets/fingerprint_key; do
  [ -f "$file" ] || { echo "Missing secret file: $file"; exit 1; }
done

echo "Configuration files are present"
