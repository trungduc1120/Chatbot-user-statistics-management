#!/usr/bin/env bash
set -euo pipefail

# Thư mục chứa Dockerfile và ứng dụng
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_NAME="dhkg_dashboard:v1.0"
CONTAINER_NAME="dhkg_dashboard"
HOST_PORT=8506
CONTAINER_PORT=8506

cd "$PROJECT_DIR"

echo "Stopping existing container $CONTAINER_NAME if it exists..."
if docker ps -a --format '{{.Names}}' | grep -Fxq "$CONTAINER_NAME"; then
  docker stop "$CONTAINER_NAME" >/dev/null 2>&1 || true
  docker rm "$CONTAINER_NAME" >/dev/null 2>&1 || true
fi

echo "Building Docker image $IMAGE_NAME..."
docker build -t "$IMAGE_NAME" .

echo "Running Docker container $CONTAINER_NAME with restart=unless-stopped..."
docker run -d \
  --name "$CONTAINER_NAME" \
  --restart unless-stopped \
  -p "$HOST_PORT:$CONTAINER_PORT" \
  -v "$(pwd)/users.db:/app/users.db" \
  "$IMAGE_NAME"

echo "Container started successfully on port $HOST_PORT."
