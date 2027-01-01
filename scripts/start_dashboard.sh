#!/usr/bin/env bash
# Start the Streamlit dashboard for local use or hosted publishing.
# Uses PORT when the host provides it; otherwise listens on 8501.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${PORT:-8501}"
exec python3 -m streamlit run dashboard/app.py \
  --server.headless true \
  --server.address 0.0.0.0 \
  --server.port "${PORT}"
