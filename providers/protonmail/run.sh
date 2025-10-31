#!/usr/bin/env bash
set -euo pipefail

# Load env if present
if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

IMAGE_TAG=emailgen-protonmail:latest

# Build (Debian 13 compatible base)
docker build -t "$IMAGE_TAG" -f Dockerfile .

# Run and mount artifacts
exec docker run --rm \
  --name emailgen-protonmail \
  --env-file ./.env \
  -v "$(pwd)/artifacts:/app/artifacts" \
  "$IMAGE_TAG"
