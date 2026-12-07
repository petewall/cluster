#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-home-assistant}"
SERVICE="${SERVICE:-home-assistant}"
LOCAL_PORT="${LOCAL_PORT:-18123}"
REMOTE_PORT="${REMOTE_PORT:-8123}"
POD="${POD:-home-assistant-0}"
CONTAINER="${CONTAINER:-home-assistant}"

usage() {
  cat >&2 <<'EOF'
Usage:
  ha-user.sh create <username> <password>
  ha-user.sh set-password <username> <new_password>
  ha-user.sh delete <username>

Environment overrides:
  NAMESPACE (default: home-assistant)
  SERVICE   (default: home)
  LOCAL_PORT (default: 18123)
  REMOTE_PORT (default: 8123)
  POD       (default: home-0)
  CONTAINER (default: home-assistant)
EOF
  exit 2
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 1
  }
}

cleanup() {
  if [[ -n "${PF_PID:-}" ]] && kill -0 "$PF_PID" >/dev/null 2>&1; then
    kill "$PF_PID" >/dev/null 2>&1 || true
    wait "$PF_PID" 2>/dev/null || true
  fi
}

[[ $# -ge 1 ]] || usage
ACTION="$1"
shift

case "$ACTION" in
  create)
    [[ $# -eq 2 ]] || usage
    USERNAME="$1"
    PASSWORD="$2"
    ;;
  set-password)
    [[ $# -eq 2 ]] || usage
    USERNAME="$1"
    PASSWORD="$2"
    ;;
  delete)
    [[ $# -eq 1 ]] || usage
    USERNAME="$1"
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    echo "Unknown action: $ACTION" >&2
    usage
    ;;
esac

require_cmd kubectl
require_cmd curl

kubectl port-forward -n "$NAMESPACE" "svc/$SERVICE" "${LOCAL_PORT}:${REMOTE_PORT}" >/tmp/ha-user-port-forward.log 2>&1 &
PF_PID=$!
trap cleanup EXIT

# Validate connection through the port-forward.
ready=false
for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${LOCAL_PORT}/manifest.json" >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 1
done

if [[ "$ready" != "true" ]]; then
  echo "Failed to connect to Home Assistant via port-forward (http://127.0.0.1:${LOCAL_PORT})." >&2
  echo "Port-forward log:" >&2
  cat /tmp/ha-user-port-forward.log >&2 || true
  exit 1
fi

case "$ACTION" in
  create)
    kubectl exec -n "$NAMESPACE" "$POD" -c "$CONTAINER" -- \
      hass --script auth -c /config add "$USERNAME" "$PASSWORD"
    ;;
  set-password)
    kubectl exec -n "$NAMESPACE" "$POD" -c "$CONTAINER" -- \
      hass --script auth -c /config change_password "$USERNAME" "$PASSWORD"
    ;;
  delete)
    # Home Assistant's auth script has no delete subcommand; remove the user via storage.
    kubectl exec -n "$NAMESPACE" "$POD" -c "$CONTAINER" -- python3 - "$USERNAME" <<'PY'
import json
import sys

username = sys.argv[1]
path = "/config/.storage/auth_provider.homeassistant"
with open(path) as f:
    data = json.load(f)

users = data.get("data", {}).get("users", [])
remaining = [u for u in users if u.get("username") != username]
if len(remaining) == len(users):
    print(f"User not found: {username}", file=sys.stderr)
    sys.exit(1)

data["data"]["users"] = remaining
with open(path, "w") as f:
    json.dump(data, f, indent=2)
    f.write("\n")

print(f"Deleted user: {username}")
PY
    echo "Note: restart Home Assistant if the deleted user can still authenticate." >&2
    ;;
esac
