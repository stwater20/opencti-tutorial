#!/usr/bin/env bash
# Start the local learning lab. Never overwrite credentials or remove volumes.
set -Eeuo pipefail
umask 077

LAB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WAIT_SECONDS="${OPENCTI_WAIT_SECONDS:-600}"
if ! [[ "$WAIT_SECONDS" =~ ^[0-9]{1,4}$ ]] || [ "$WAIT_SECONDS" -lt 1 ] || [ "$WAIT_SECONDS" -gt 3600 ]; then
  printf '%s\n' 'ERROR: OPENCTI_WAIT_SECONDS must be an integer from 1 to 3600.' >&2
  exit 2
fi
for tool in docker python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    printf 'ERROR: %s is required. Install it first, then run this script again.\n' "$tool" >&2
    exit 2
  fi
done

DOCKER=(docker)
SELECTED_CONTEXT="${OPENCTI_DOCKER_CONTEXT:-${DOCKER_CONTEXT:-}}"
if [ -n "$SELECTED_CONTEXT" ]; then
  DOCKER+=(--context "$SELECTED_CONTEXT")
elif [ -n "${DOCKER_HOST:-}" ]; then
  case "$DOCKER_HOST" in
    unix://*|npipe://*) ;;
    *) printf '%s\n' 'ERROR: This quick start expects a local Docker engine. Unset remote DOCKER_HOST or select a local OPENCTI_DOCKER_CONTEXT.' >&2; exit 2 ;;
  esac
fi
if ! "${DOCKER[@]}" compose version >/dev/null 2>&1; then
  printf '%s\n' 'ERROR: Docker Compose v2 is unavailable. Install/enable the Compose plugin and retry.' >&2
  exit 2
fi
if ! compose_help="$("${DOCKER[@]}" compose up --help 2>/dev/null)"; then
  printf '%s\n' 'ERROR: Could not inspect Docker Compose startup options. Check the Compose installation and retry.' >&2
  exit 2
fi
if [[ "$compose_help" != *--wait-timeout* ]]; then
  printf '%s\n' 'ERROR: Update Docker Compose to a version supporting up --wait and --wait-timeout.' >&2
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
  *) printf '%s\n' 'ERROR: The selected Docker context is not a local socket. This quick start does not deploy to a remote engine.' >&2; exit 2 ;;
esac
if ! "${DOCKER[@]}" info >/dev/null 2>&1; then
  printf '%s\n' 'ERROR: Docker is not reachable. Start Docker Desktop or your local Colima profile, then retry.' >&2
  exit 2
fi

cd "$LAB_DIR"
COMPOSE=("${DOCKER[@]}" compose --env-file "$LAB_DIR/.env" -f "$LAB_DIR/compose.yaml")
stage='credential initialization'
failed() {
  result=$?
  printf '\nERROR: Quick start stopped during %s (exit %s).\n' "$stage" "$result" >&2
  printf '%s\n' 'Existing configuration and volumes were kept. Running containers may remain running.' >&2
  printf '%s\n' 'Check Docker resources, image downloads, port 18080 and container status. Fix the cause and rerun the same command.' >&2
  printf '%s\n' 'Do not delete volumes or regenerate .env to repair a startup error. Never publish .env or unredacted logs.' >&2
  exit "$result"
}
trap failed ERR

if [ -e .env ]; then
  printf '%s\n' 'KEEP: lab/.env already exists; its credentials and encryption key are unchanged.'
else
  python3 "$LAB_DIR/init-env.py"
fi
stage='Compose configuration validation'
"${COMPOSE[@]}" config --quiet
printf '%s\n' 'PASS: Compose configuration is valid. The bundled web port binds only to 127.0.0.1:18080.'
stage='image download and container startup'
printf 'START: Starting the core lab; health wait limit is %s seconds after startup begins.\n' "$WAIT_SECONDS"
"${COMPOSE[@]}" up -d --wait --wait-timeout "$WAIT_SECONDS"
stage='HTTP and password-login verification'
python3 "$LAB_DIR/http-check.py"
printf '\n%s\n' 'READY: http://localhost:18080'
printf '%s\n' 'Read OPENCTI_ADMIN_EMAIL and OPENCTI_ADMIN_PASSWORD privately in lab/.env to sign in.'
printf '%s\n' 'This verifies the core platform and login, not every connector or intelligence import.'
printf '%s\n' 'Stop without deleting data: bash lab/stop.sh (from the repository root; use the same context setting).'
