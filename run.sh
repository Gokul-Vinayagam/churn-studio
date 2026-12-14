#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then
  python3.12 -m venv .venv
fi
source .venv/bin/activate
if [[ ! -f .venv/.churn-ready ]] || [[ requirements.txt -nt .venv/.churn-ready ]]; then
  python -m pip install -r requirements.txt
  python -m pip install -e . --no-deps
  touch .venv/.churn-ready
fi
exec python -m streamlit run app/main.py --server.address=127.0.0.1
