#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "$0")/_common.sh"
resolve_run_dir 3

log "Phase 3: STWO proofs for each PIE (simple bootloader run)"
require_file "${PIE_A}"
require_file "${PIE_B}"

maybe_verify="$(proof_verify_flag)"

for PIE in "${PIE_A}" "${PIE_B}"; do
  PIE_LABEL="$(basename "${PIE}" .zip)"
  LEAF_INPUT="${BOOTLOADER_DIR}/simple_bootloader_input_${PIE_LABEL}.json"

  python3 "${ROOT_DIR}/scripts/make_simple_bootloader_input.py" \
    --output "${LEAF_INPUT}" \
    --pie "${PIE}" \
    --hash pedersen \
    --single-page

  PROOF_PATH="${PROOF_DIR}/${PIE_LABEL}_proof.json"
  OUTPUT_PATH="${PROOF_DIR}/${PIE_LABEL}_bootloader_output.json"

  (cd "${PROVING_UTILS_DIR}" && \
    cargo run -p stwo_run_and_prove -- \
      --program "${SIMPLE_BOOTLOADER_PROGRAM}" \
      --program_input "${LEAF_INPUT}" \
      --proof_path "${PROOF_PATH}" \
      --proof-format "${STWO_PROOF_FORMAT}" \
      --program_output "${OUTPUT_PATH}" \
      ${maybe_verify})

  log "Proof generated: ${PROOF_PATH}"
  log "Bootloader output: ${OUTPUT_PATH}"
done
