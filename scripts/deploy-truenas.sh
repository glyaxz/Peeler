#!/bin/sh
set -eu

IMAGE_VERSION=${1:?image version is required}
case "$IMAGE_VERSION" in
  sha-[0-9a-f]*) ;;
  *)
    echo "Unexpected image version" >&2
    exit 1
    ;;
esac

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEPLOY_DIR=$(dirname -- "$SCRIPT_DIR")
cd "$DEPLOY_DIR"

cleanup() {
  docker logout ghcr.io >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

CONTAINER_ID=$(docker compose ps -q peeler 2>/dev/null || true)
PREVIOUS_IMAGE=
if [ -n "$CONTAINER_ID" ]; then
  PREVIOUS_IMAGE=$(docker inspect -f '{{.Config.Image}}' "$CONTAINER_ID" 2>/dev/null || true)
fi
PREVIOUS_VERSION=
case "$PREVIOUS_IMAGE" in
  *:*) PREVIOUS_VERSION=${PREVIOUS_IMAGE##*:} ;;
esac

export PEELER_VERSION=$IMAGE_VERSION
docker compose pull peeler
docker compose up -d --no-build peeler

HEALTH_OK=false
for attempt in 1 2 3 4 5 6 7 8 9 10; do
  CONTAINER_ID=$(docker compose ps -q peeler 2>/dev/null || true)
  if [ -n "$CONTAINER_ID" ]; then
    HEALTH_STATUS=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$CONTAINER_ID")
    if [ "$HEALTH_STATUS" = healthy ]; then
      HEALTH_OK=true
      break
    fi
  fi
  sleep 3
done

if [ "$HEALTH_OK" != true ]; then
  if [ -n "$PREVIOUS_VERSION" ]; then
    export PEELER_VERSION=$PREVIOUS_VERSION
    docker compose up -d --no-build peeler
  fi
  echo "Deployment failed container health check" >&2
  exit 1
fi

docker compose ps peeler
