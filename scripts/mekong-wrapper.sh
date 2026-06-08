#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

AUTO=0
if [[ "${1:-}" == "--auto" ]]; then
  AUTO=1
  shift
fi

if [[ $# -eq 0 ]]; then
  exec python3 -m src.main
fi

COMMAND="$1"
shift

ARGS=("$COMMAND" "$@")
if [[ "$COMMAND" == "cook-auto" && "$AUTO" == "1" ]]; then
  HAS_AUTO=0
  for arg in "${ARGS[@]}"; do
    if [[ "$arg" == "--auto" ]]; then
      HAS_AUTO=1
      break
    fi
  done
  if [[ "$HAS_AUTO" == "0" ]]; then
    ARGS+=("--auto")
  fi
fi

exec python3 -m src.main "${ARGS[@]}"
