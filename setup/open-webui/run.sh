#!/bin/sh
# Start Open WebUI in Docker on the same host as Ollama.
# --network host: reaches Ollama at 127.0.0.1:11434 and listens on port 8080.
# Data (accounts, chats, settings) lives in the "open-webui" Docker volume.
set -eu

IMAGE=ghcr.io/open-webui/open-webui:v0.13.5
ENV_FILE=/root/open-webui.env

[ -f "$ENV_FILE" ] || { echo "Missing $ENV_FILE (see open-webui.env.example)"; exit 1; }
grep -q '^WEBUI_SECRET_KEY=' "$ENV_FILE" || { echo "Add WEBUI_SECRET_KEY to $ENV_FILE first"; exit 1; }

docker pull "$IMAGE"
docker rm -f open-webui 2>/dev/null || true
docker run -d \
  --name open-webui \
  --restart unless-stopped \
  --network host \
  --env-file "$ENV_FILE" \
  -v open-webui:/app/backend/data \
  "$IMAGE"

echo "Open WebUI starting on http://<this-host>:8080 (first start takes ~1-2 min)"
