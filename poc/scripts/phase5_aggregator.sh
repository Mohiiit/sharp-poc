#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "$0")/_common.sh"
resolve_run_dir 5

log "Phase 5: Run Starknet Aggregator"

BOOTLOADER_OUTPUT_BOTH="${BOOTLOADER_DIR}/simple_bootloader_output_both.json"
require_file "${BOOTLOADER_OUTPUT_BOTH}"

AGGREGATOR_PIE="${AGGREGATOR_DIR}/aggregator.pie.zip"
AGGREGATOR_DA="${AGGREGATOR_DIR}/da_segment.json"
AGGREGATOR_INPUT="${AGGREGATOR_DIR}/aggregator_input.json"
AGGREGATOR_OUTPUT="${AGGREGATOR_DIR}/aggregator_output.json"

python3 "${ROOT_DIR}/scripts/make_aggregator_input.py" \
  --bootloader-output "${BOOTLOADER_OUTPUT_BOTH}" \
  --layout "${AGGREGATOR_LAYOUT}" \
  --cairo-pie-zip "${AGGREGATOR_PIE}" \
  --da-path "${AGGREGATOR_DA}" \
  --chain-id "${AGGREGATOR_CHAIN_ID}" \
  --fee-token "${AGGREGATOR_FEE_TOKEN_ADDRESS}" \
  --full-output "${AGGREGATOR_FULL_OUTPUT}" \
  --debug-mode "${AGGREGATOR_DEBUG_MODE}" \
  --output "${AGGREGATOR_INPUT}"

(cd "${SEQUENCER_DIR}" && \
  cargo run -p starknet_committer_and_os_cli -- \
    run-aggregator \
    -i "${AGGREGATOR_INPUT}" \
    -o "${AGGREGATOR_OUTPUT}")

log "Aggregator output: ${AGGREGATOR_OUTPUT}"
log "Aggregator Cairo PIE: ${AGGREGATOR_PIE}"
