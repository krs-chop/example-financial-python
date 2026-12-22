#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Error: $PYTHON_BIN was not found. Install Python 3.10+ and try again." >&2
    exit 1
fi

if ! "$PYTHON_BIN" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))'; then
    echo "Error: Python 3.10 or newer is required." >&2
    exit 1
fi

if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example; add an optional FRED_API_KEY if needed."
fi

if [[ ! -x .venv/bin/python ]]; then
    echo "Creating the local virtual environment..."
    "$PYTHON_BIN" -m venv .venv
fi

echo "Checking Python dependencies..."
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt

echo "Running the full data and chart workflow..."
.venv/bin/python -m app.run_all
