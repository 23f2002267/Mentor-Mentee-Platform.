#!/usr/bin/env bash

set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$ROOT_DIR/venv"
STARTUP_SCRIPT="$ROOT_DIR/startup.sh"

echo "Checking required tools..."

for command_name in python3 npm; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        echo "Required command not found: $command_name" >&2
        exit 1
    fi
done

if [[ ! -f "$STARTUP_SCRIPT" ]]; then
    echo "startup.sh not found at $STARTUP_SCRIPT" >&2
    exit 1
fi

if [[ ! -d "$VENV_DIR" ]]; then
    echo "Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR"
elif [[ ! -f "$VENV_DIR/bin/activate" ]]; then
    echo "The existing venv directory is not a Python virtual environment." >&2
    echo "Remove $VENV_DIR and run setup.sh again." >&2
    exit 1
fi

echo "Installing backend dependencies..."
"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/python" -m pip install -r "$BACKEND_DIR/requirements-dev.txt"

if [[ ! -f "$BACKEND_DIR/.env" ]]; then
    echo "Creating backend/.env from .env.example..."
    cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
    echo "Review backend/.env and add your AIPIPE_TOKEN before using AI features."
fi

echo "Installing frontend dependencies..."
(
    cd "$FRONTEND_DIR"
    npm install
)

chmod +x "$STARTUP_SCRIPT"

echo "Setup complete. Starting the application..."
exec "$STARTUP_SCRIPT"
