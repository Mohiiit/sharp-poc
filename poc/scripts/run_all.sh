#!/usr/bin/env bash
set -euo pipefail

# Ensures a single RUN_ID is used across phases.
if [[ -z "${RUN_ID:-}" ]]; then
  RUN_ID="$(date +%Y%m%d-%H%M%S)"
  export RUN_ID
fi

SCRIPT_DIR="$(dirname "$0")"

"${SCRIPT_DIR}/phase1_pies.sh"
"${SCRIPT_DIR}/phase2_simple_bootloader.sh"
"${SCRIPT_DIR}/phase3_stwo_proofs.sh"
"${SCRIPT_DIR}/phase4_cairo_verifier.sh"
"${SCRIPT_DIR}/phase5_aggregator.sh"

