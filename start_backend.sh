#!/usr/bin/env sh
set -eu

PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BACKEND_DIR="$PROJECT_DIR/backend"
ENV_FILE="$BACKEND_DIR/.env"

if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
  PYTHON="$PROJECT_DIR/.venv/bin/python"
elif [ -x "$BACKEND_DIR/.venv/bin/python" ]; then
  PYTHON="$BACKEND_DIR/.venv/bin/python"
else
  echo "Backend Python virtual environment was not found. Create it with: python3 -m venv .venv" >&2
  exit 1
fi

if [ ! -f "$ENV_FILE" ] && [ -z "${DB_PASSWORD:-}" ]; then
  echo "MySQL configuration is missing. Copy backend/.env.example to backend/.env and fill the blank values." >&2
  exit 1
fi

cd "$BACKEND_DIR"

echo "==> Backend directory: $BACKEND_DIR"
echo "==> Running Django system checks"
"$PYTHON" manage.py check

echo "==> Running database migrations"
"$PYTHON" manage.py migrate

echo "==> Starting Django dev server: http://127.0.0.1:8000"
exec "$PYTHON" manage.py runserver 127.0.0.1:8000
