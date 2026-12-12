#!/bin/bash
# Rob Santa launcher.
#   bash run.sh            practice mode, no keys needed
#   bash run.sh ENV_ID     real Grok, secrets from your 1Password Environment
set -e
cd "$(dirname "$0")"
PORT="${PORT:-8766}"

if [ ! -x .venv/bin/python ]; then
  echo "First run: installing (about a minute)..."
  python3 -m venv .venv
  .venv/bin/pip install -q openai requests
fi

if [ -z "$1" ]; then
  exec .venv/bin/python -B rob_santa.py --demo --port "$PORT"
fi
exec op run --environment "$1" -- .venv/bin/python -B rob_santa.py --port "$PORT"
