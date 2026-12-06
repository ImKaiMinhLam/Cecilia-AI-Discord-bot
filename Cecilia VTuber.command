#!/bin/sh
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$APP_DIR/.venv/bin/python" "$APP_DIR/mimi_vtuber_app.py"
