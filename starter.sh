#!/bin/bash
# Santa's Shopping Elf (the starter project).
#   bash starter.sh            replays the recorded run, no setup needed
#   bash starter.sh ENV_ID     live run with your 1Password Environment
cd "$(dirname "$0")"

if [ -z "$1" ]; then
  cat <<'RUN'
*** RECORDED RUN from 12 December (a replay, not live) ***

Wish: "A cozy jacket for my brother, under $60"

🔐 Secrets loaded from 1Password...
🔎 Searching the workshop for 'cozy jacket'...
🛒 Buying product 3 with details from 1Password...

🎁 Done! I found a cozy jacket that fits your brother perfectly.
   Order ID: 11
   Gift:     Mens Cotton Jacket
   Total:    $55.99
   Payment:  test card ending 4242
   Shipping: <concealed by 1Password>, at the address saved in 1Password
   Status:   Test order. No charge, nothing ships.
RUN
  exit 0
fi

set -e
if [ ! -x .venv/bin/python ]; then
  echo "First run: installing..."
  python3 -m venv .venv
  .venv/bin/pip install -q openai requests
fi
exec op run --environment "$1" -- .venv/bin/python -B elf_agent.py "${2:-A cozy jacket for my brother, under \$60}"
