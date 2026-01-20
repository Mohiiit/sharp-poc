#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "$0")/_common.sh"
resolve_run_dir 1

log "Phase 1: SNOS PIE generation (or reuse pre-generated)"
log "Artifacts: ${ARTIFACT_DIR}"

if [[ "${SKIP_PIE:-false}" == "true" ]]; then
  if [[ -z "${PREGEN_PIE_A:-}" || -z "${PREGEN_PIE_B:-}" ]]; then
    echo "PREGEN_PIE_A and PREGEN_PIE_B must be set when SKIP_PIE=true" >&2
    exit 1
  fi
  cp -f "${PREGEN_PIE_A}" "${PIE_A}"
  cp -f "${PREGEN_PIE_B}" "${PIE_B}"
  log "Copied pre-generated PIEs to ${PIE_DIR}"
  exit 0
fi

(cd "${SNOS_DIR}" && \
  cargo run -p generate-pie -- \
    --blocks "${BLOCK_A}" \
    --rpc-url "${SNOS_RPC_URL}" \
    --layout "${SNOS_LAYOUT}" \
    --chain "${SNOS_NETWORK}" \
    --strk-fee-token-address "${SNOS_STRK_FEE_TOKEN_ADDRESS}" \
    --eth-fee-token-address "${SNOS_ETH_FEE_TOKEN_ADDRESS}" \
    --output "${PIE_A}")

(cd "${SNOS_DIR}" && \
  cargo run -p generate-pie -- \
    --blocks "${BLOCK_B}" \
    --rpc-url "${SNOS_RPC_URL}" \
    --layout "${SNOS_LAYOUT}" \
    --chain "${SNOS_NETWORK}" \
    --strk-fee-token-address "${SNOS_STRK_FEE_TOKEN_ADDRESS}" \
    --eth-fee-token-address "${SNOS_ETH_FEE_TOKEN_ADDRESS}" \
    --output "${PIE_B}")

log "Generated PIEs: ${PIE_A}, ${PIE_B}"
