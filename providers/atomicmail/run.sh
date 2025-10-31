#!/usr/bin/env bash
set -euo pipefail

# Load env if present
if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

NAME="emailgen-atomicmail"

echo "Building ${NAME} image..."
docker build -t ${NAME} -f Dockerfile .

echo "Running ${NAME} container..."
docker run --rm \
  --name ${NAME} \
  --env-file .env \
  -v "$(pwd)/artifacts:/app/artifacts" \
  ${NAME}

# Copy result to provider root for easy access
if [ -f "artifacts/result.json" ]; then
  cp artifacts/result.json result.json
fi