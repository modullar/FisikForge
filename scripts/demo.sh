#!/usr/bin/env bash
# The DEMO.md commands in order. SKIP_LOAD=1 skips the 2 minute load.
# Creates one real GitHub issue per run. Stop the Streamlit UI first.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
CHECKPOINT=01M9XXG0MFW291JKEXXDRXRCEG
step() { printf '\n=== %s\n' "$1"; }

step "0. reset feedback from earlier demos"; "$PY" app.py reset-feedback
step "1. proposal without memory"; "$PY" app.py propose BR-207 --no-memory
step "2. load memory, then ask in a new process"
[ "${SKIP_LOAD:-0}" = 1 ] || "$PY" app.py load
"$PY" app.py ask "Why was the 2 mm version of BR-114 rejected?"
step "3. proposal with memory, and open a change request"; "$PY" app.py propose BR-207 --open-ecr
step "4a. BR-310 before feedback"; "$PY" app.py propose BR-310
step "4b. engineer feedback"
"$PY" app.py feedback BR-207 material_1.4404_to_1.4301 reject "Customer spec requires 1.4404 in washdown zones"
step "4c. BR-310 after feedback, new process"; "$PY" app.py propose BR-310
step "5. the Entire checkpoint"; entire checkpoint explain "$CHECKPOINT" --no-pager
step "6. the app explains its own design"
"$PY" app.py ask "Why does the agent query memory the way it does, and which checkpoint shows it?"
