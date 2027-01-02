#!/usr/bin/env bash
# Start the Streamlit dashboard for local use or hosted publishing.
# Uses PORT when the host provides it; otherwise listens on 8501.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${PORT:-8501}"
# Hosted Python runtimes load the ASGI object in app.py. Local runs use the same object.
exec python3 -m uvicorn app:app --host 0.0.0.0 --port "${PORT}"
