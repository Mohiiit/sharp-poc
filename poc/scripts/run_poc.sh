#!/usr/bin/env bash
set -euo pipefail

# Backwards-compatible wrapper that runs all phases in order.
SCRIPT_DIR="$(dirname "$0")"
exec "${SCRIPT_DIR}/run_all.sh"
