#!/usr/bin/env bash
# Stop the core lab only. Preserve containers, configuration and named volumes.
set -Eeuo pipefail
LAB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DOCKER=(docker)
SELECTED_CONTEXT="${OPENCTI_DOCKER_CONTEXT:-${DOCKER_CONTEXT:-}}"
if [ -n "$SELECTED_CONTEXT" ]; then
  DOCKER+=(--context "$SELECTED_CONTEXT")
fi
if ! command -v docker >/dev/null 2>&1 || ! "${DOCKER[@]}" compose version >/dev/null 2>&1; then
  printf '%s\n' 'ERROR: Docker with Compose v2 is required.' >&2
  exit 2
fi
engine_host="${DOCKER_HOST:-}"
if [ -n "$SELECTED_CONTEXT" ] || [ -z "$engine_host" ]; then
  if ! engine_host="$("${DOCKER[@]}" context inspect --format '{{.Endpoints.docker.Host}}' 2>/dev/null)"; then
    printf '%s\n' 'ERROR: Could not inspect the selected Docker context. Check its name and local engine configuration.' >&2
    exit 2
  fi
fi
case "$engine_host" in
  unix://*|npipe://*) ;;
  *) printf '%s\n' 'ERROR: The selected Docker engine is not a local socket. Nothing was stopped.' >&2; exit 2 ;;
esac
if [ ! -f "$LAB_DIR/.env" ]; then
  printf '%s\n' 'ERROR: lab/.env is missing. Nothing was stopped; do not recreate secrets for an existing lab.' >&2
  exit 2
fi
"${DOCKER[@]}" compose --env-file "$LAB_DIR/.env" -f "$LAB_DIR/compose.yaml" stop
printf '%s\n' 'STOPPED: Core lab containers stopped. Configuration, containers and volumes are preserved.'
printf '%s\n' 'Optional external-source connectors belong to their overlays; stop those separately using their documented commands.'
