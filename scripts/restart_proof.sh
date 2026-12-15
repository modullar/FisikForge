#!/usr/bin/env bash
# Load memory, then ask in a separate process: proves memory survives a restart.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
"$PY" app.py load
echo "--- new process ---"
"$PY" app.py ask "Why was the 2 mm version of BR-114 rejected?"
