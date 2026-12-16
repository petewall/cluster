#!/usr/bin/env bash
# Fail if any tracked YAML manifest is a plaintext Kubernetes Secret.
# Secrets in this repo must be SealedSecrets (kind: SealedSecret).
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/../.."

status=0
while IFS= read -r -d '' f; do
  # Match top-level "kind: Secret" (not SealedSecret, ExternalSecret, etc.)
  if grep -nE '^kind:[[:space:]]+Secret[[:space:]]*$' "$f" >/dev/null 2>&1; then
    echo "ERROR: plaintext Kubernetes Secret found (use a SealedSecret instead): $f" >&2
    grep -nE '^kind:[[:space:]]+Secret[[:space:]]*$' "$f" >&2
    status=1
  fi
done < <(git ls-files -z -- '*.yaml' '*.yml')

if [ "$status" -ne 0 ]; then
  echo "" >&2
  echo "Seal secrets with: kubeseal --cert sealed-secrets.cert --format yaml < secret.yaml > sealed-secret.yaml" >&2
  exit 1
fi

echo "OK: no plaintext Kubernetes Secret manifests found."
