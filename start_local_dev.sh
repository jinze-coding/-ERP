#!/usr/bin/env sh
set -eu

PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  trap - INT TERM EXIT
  if [ -n "$BACKEND_PID" ]; then
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
  if [ -n "$FRONTEND_PID" ]; then
    kill "$FRONTEND_PID" 2>/dev/null || true
    wait "$FRONTEND_PID" 2>/dev/null || true
  fi
}

trap 'exit 130' INT
trap 'exit 143' TERM
trap cleanup EXIT

"$PROJECT_DIR/start_backend.sh" &
BACKEND_PID=$!
"$PROJECT_DIR/start_frontend.sh" &
FRONTEND_PID=$!

echo "==> Backend: http://127.0.0.1:8000"
echo "==> Frontend: http://127.0.0.1:3001"
echo "==> Press Ctrl+C to stop both processes"

while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$FRONTEND_PID" 2>/dev/null; do
  sleep 1
done

STATUS=0
if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
  wait "$BACKEND_PID" || STATUS=$?
  BACKEND_PID=""
else
  wait "$FRONTEND_PID" || STATUS=$?
  FRONTEND_PID=""
fi
exit "$STATUS"
