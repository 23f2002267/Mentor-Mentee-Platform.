#!/usr/bin/env bash

set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$ROOT_DIR/venv"

if [[ ! -f "$VENV_DIR/bin/activate" ]]; then
    echo "Virtual environment not found at $VENV_DIR" >&2
    echo "Create it with: python3 -m venv \"$VENV_DIR\"" >&2
    exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
    echo "Frontend dependencies are not installed." >&2
    echo "Run: cd \"$FRONTEND_DIR\" && npm install" >&2
    exit 1
fi

source "$VENV_DIR/bin/activate"

echo "Starting PostgreSQL..."
sudo service postgresql start

echo "Starting Redis..."
sudo service redis-server start

pids=()

cleanup() {
    local exit_code=$?
    trap - EXIT INT TERM

    if ((${#pids[@]})); then
        echo "Stopping application processes..."
        kill "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi

    exit "$exit_code"
}

trap cleanup EXIT INT TERM

echo "Starting FastAPI..."
(
    cd "$BACKEND_DIR"
    exec python3 -m uvicorn app.main:app --reload
) &
pids+=($!)

echo "Starting Celery worker..."
(
    cd "$BACKEND_DIR"
    exec python3 -m celery -A app.worker worker --pool=solo --loglevel=INFO
) &
pids+=($!)

echo "Starting Celery beat..."
(
    cd "$BACKEND_DIR"
    exec python3 -m celery -A app.worker beat --loglevel=INFO
) &
pids+=($!)

echo "Starting frontend..."
(
    cd "$FRONTEND_DIR"
    exec npm run dev
) &
pids+=($!)

echo "All application processes started. Press Ctrl+C to stop them."

# Exit when one of the application processes stops.
wait -n "${pids[@]}"
