#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "$0")/_common.sh"
resolve_run_dir 4

log "Phase 4: Cairo verifier on each STWO proof"

if ! compgen -G "${PROOF_DIR}/*_proof.json" > /dev/null; then
  echo "No proof files found in ${PROOF_DIR}" >&2
  exit 1
fi

for PROOF in "${PROOF_DIR}"/*_proof.json; do
  PROOF_BASENAME="$(basename "${PROOF}" _proof.json)"
  VERIFIER_INPUT="${VERIFIER_DIR}/${PROOF_BASENAME}_verifier_input.json"
  VERIFIER_OUTPUT="${VERIFIER_DIR}/${PROOF_BASENAME}_verifier_output.json"

  python3 "${ROOT_DIR}/scripts/wrap_proof_for_verifier.py" \
    --proof "${PROOF}" \
    --output "${VERIFIER_INPUT}"

  (cd "${PROVING_UTILS_DIR}" && \
    cargo run -p cairo-program-runner --bin cairo_program_runner -- \
      --program "${CAIRO_VERIFIER_PROGRAM}" \
      --program_input "${VERIFIER_INPUT}" \
      --layout "${VERIFIER_LAYOUT}" \
      --outputs_file "${VERIFIER_OUTPUT}")

  log "Verifier output: ${VERIFIER_OUTPUT}"
done
