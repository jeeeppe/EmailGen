#!/usr/bin/env bash
set -euo pipefail

if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

IMAGE_TAG=emailgen-guerrillamail:latest

docker build -t "$IMAGE_TAG" -f Dockerfile .

exec docker run --rm \
  --name emailgen-guerrillamail \
  --env-file ./.env \
  -v "$(pwd)/artifacts:/app/artifacts" \
  "$IMAGE_TAG"
