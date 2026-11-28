#!/usr/bin/env bash
# Manage only the disposable workshop exercise files.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
case "${1:-help}" in
  prepare) python3 "$ROOT/prepare.py" ;;
  reset) python3 "$ROOT/prepare.py" --reset ;;
  save-direct) python3 "$ROOT/save_evidence.py" ;;
  help|--help|-h) echo "Usage: bash 03_sandboxing/run.sh prepare|save-direct|reset" ;;
  *) echo "Usage: bash 03_sandboxing/run.sh prepare|save-direct|reset" >&2; exit 2 ;;
esac
