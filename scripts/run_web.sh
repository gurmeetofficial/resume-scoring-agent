#!/usr/bin/env bash
set -euo pipefail

if [ ! -d "src/resume_matcher_agent" ]; then
  echo "Agent directory not found. Run from project root." >&2
  exit 1
fi

if [ -z "${VIRTUAL_ENV:-}" ]; then
  echo "Activate your Python environment before running this script." >&2
  exit 1
fi

export PYTHONPATH="$(pwd)/src:${PYTHONPATH:-}"

adk web --reload_agents src "$@"
