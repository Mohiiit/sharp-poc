#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "$0")/_common.sh"
resolve_run_dir 2

log "Phase 2: Simple bootloader over both PIEs (aggregator bootloader_output)"
require_file "${PIE_A}"
require_file "${PIE_B}"

BOOTLOADER_INPUT_BOTH="${BOOTLOADER_DIR}/simple_bootloader_input_both.json"
BOOTLOADER_OUTPUT_BOTH="${BOOTLOADER_DIR}/simple_bootloader_output_both.json"
BOOTLOADER_PIE_BOTH="${BOOTLOADER_DIR}/simple_bootloader_output_both.pie.zip"

python3 "${ROOT_DIR}/scripts/make_simple_bootloader_input.py" \
  --output "${BOOTLOADER_INPUT_BOTH}" \
  --pie "${PIE_A}" \
  --pie "${PIE_B}" \
  --hash pedersen \
  --single-page

(cd "${PROVING_UTILS_DIR}" && \
  cargo run -p cairo-program-runner --bin cairo_program_runner -- \
    --program "${SIMPLE_BOOTLOADER_PROGRAM}" \
    --program_input "${BOOTLOADER_INPUT_BOTH}" \
    --layout "${BOOTLOADER_LAYOUT}" \
    --outputs_file "${BOOTLOADER_OUTPUT_BOTH}" \
    --cairo_pie_output "${BOOTLOADER_PIE_BOTH}")

log "Bootloader output: ${BOOTLOADER_OUTPUT_BOTH}"
