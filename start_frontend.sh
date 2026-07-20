#!/usr/bin/env sh
set -eu

PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
FRONTEND_DIR="$PROJECT_DIR/frontend"

if ! command -v npm >/dev/null 2>&1; then
  echo "npm was not found. Install Node.js 20 LTS or newer." >&2
  exit 1
fi

if [ ! -f "$FRONTEND_DIR/package-lock.json" ]; then
  echo "Frontend lock file not found: $FRONTEND_DIR/package-lock.json" >&2
  exit 1
fi

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "Frontend dependencies are not installed. Run: cd frontend && npm ci" >&2
  exit 1
fi

cd "$FRONTEND_DIR"

echo "==> Frontend directory: $FRONTEND_DIR"
echo "==> Starting Vite dev server: http://127.0.0.1:3001"
exec npm run dev -- --host 127.0.0.1
