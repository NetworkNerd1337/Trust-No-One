#!/usr/bin/env bash
# Start the Gatehouse portal API on 127.0.0.1:8000, outside Docker.
# Run this from the repo root, after Lab 00 created the virtualenv.
# With no GATEHOUSE_IDP/GATEHOUSE_VAULT set the API runs on the
# in-memory stand-ins; the full stack — real Keycloak and Vault —
# comes from `docker compose up -d`. See Lab 00.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "No .venv found. Do Lab 00 first: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

.venv/bin/python -m uvicorn gatehouse.api:app --host 127.0.0.1 --port 8000
