#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="${ROOT_DIR:-$(cd "${SCRIPT_DIR}/.." && pwd)}"
# shellcheck source=/dev/null
source "${ROOT_DIR}/config/env.sh"

log() {
  printf "[%s] %s\n" "$(date +%H:%M:%S)" "$*"
}

resolve_run_dir() {
  local phase="$1"
  local latest_link="${ARTIFACT_ROOT}/latest"

  if [[ -n "${RUN_ID:-}" ]]; then
    ARTIFACT_DIR="${ARTIFACT_ROOT}/${RUN_ID}"
  elif [[ -L "${latest_link}" ]]; then
    ARTIFACT_DIR="$(readlink "${latest_link}")"
    RUN_ID="$(basename "${ARTIFACT_DIR}")"
  elif [[ "${phase}" == "1" ]]; then
    RUN_ID="$(date +%Y%m%d-%H%M%S)"
    ARTIFACT_DIR="${ARTIFACT_ROOT}/${RUN_ID}"
  else
    echo "RUN_ID not set and no latest run found. Rerun phase 1 or set RUN_ID." >&2
    exit 1
  fi

  mkdir -p "${ARTIFACT_DIR}"
  ln -sfn "${ARTIFACT_DIR}" "${latest_link}"

  PIE_DIR="${ARTIFACT_DIR}/pies"
  BOOTLOADER_DIR="${ARTIFACT_DIR}/bootloader"
  PROOF_DIR="${ARTIFACT_DIR}/proofs"
  VERIFIER_DIR="${ARTIFACT_DIR}/verifier"
  AGGREGATOR_DIR="${ARTIFACT_DIR}/aggregator"
  FINAL_DIR="${ARTIFACT_DIR}/final"

  mkdir -p "${PIE_DIR}" "${BOOTLOADER_DIR}" "${PROOF_DIR}" "${VERIFIER_DIR}" "${AGGREGATOR_DIR}" "${FINAL_DIR}"

  PIE_A="${PIE_DIR}/pie_a.zip"
  PIE_B="${PIE_DIR}/pie_b.zip"
}

require_file() {
  local path="$1"
  if [[ ! -f "${path}" ]]; then
    echo "Missing required file: ${path}" >&2
    exit 1
  fi
}

proof_verify_flag() {
  if [[ "${STWO_VERIFY}" == "true" ]]; then
    echo "--verify"
  fi
}
