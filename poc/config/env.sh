#!/usr/bin/env bash

# Base paths (override via env if needed).
KARNOT_ROOT="${KARNOT_ROOT:-/Users/mohit/Desktop/karnot}"
SNOS_DIR="${SNOS_DIR:-${KARNOT_ROOT}/snos}"
PROVING_UTILS_DIR="${PROVING_UTILS_DIR:-${KARNOT_ROOT}/proving-utils}"
SEQUENCER_DIR="${SEQUENCER_DIR:-${KARNOT_ROOT}/sequencer}"

# Network config (placeholders are fine for POC iteration).
SNOS_NETWORK="${SNOS_NETWORK:-sepolia}"
SNOS_RPC_URL="${SNOS_RPC_URL:-https://pathfinder-sepolia.d.karnot.xyz}"
SNOS_STRK_FEE_TOKEN_ADDRESS="${SNOS_STRK_FEE_TOKEN_ADDRESS:-0x04718f5a0fc34cc1af16a1cdee98ffb20c31f5cd61d6ab07201858f4287c938d}"
SNOS_ETH_FEE_TOKEN_ADDRESS="${SNOS_ETH_FEE_TOKEN_ADDRESS:-0x049d36570d4e46f48e99674bd3fcc84644ddd6b96f7c741b1562b82f9e004dc7}"

# One block per SNOS run for POC. Override with real block numbers.
BLOCK_A="${BLOCK_A:-924015}"
BLOCK_B="${BLOCK_B:-924016}"

# Pre-generated PIEs (used when SKIP_PIE=true).
PREGEN_PIE_A="${PREGEN_PIE_A:-}"
PREGEN_PIE_B="${PREGEN_PIE_B:-}"

# Layouts (tunable during POC).
SNOS_LAYOUT="${SNOS_LAYOUT:-all_cairo}"
BOOTLOADER_LAYOUT="${BOOTLOADER_LAYOUT:-all_cairo}"
VERIFIER_LAYOUT="${VERIFIER_LAYOUT:-recursive_with_poseidon}"
AGGREGATOR_LAYOUT="${AGGREGATOR_LAYOUT:-all_cairo}"

# Programs (compiled JSONs).
SIMPLE_BOOTLOADER_PROGRAM="${SIMPLE_BOOTLOADER_PROGRAM:-${PROVING_UTILS_DIR}/crates/cairo-program-runner-lib/resources/compiled_programs/bootloaders/simple_bootloader_compiled.json}"
APPLICATIVE_BOOTLOADER_PROGRAM="${APPLICATIVE_BOOTLOADER_PROGRAM:-${PROVING_UTILS_DIR}/crates/cairo-program-runner-lib/resources/compiled_programs/bootloaders/applicative_bootloader_compiled.json}"
CAIRO_VERIFIER_PROGRAM="${CAIRO_VERIFIER_PROGRAM:-${PROVING_UTILS_DIR}/crates/cairo-program-runner-lib/resources/compiled_programs/verifiers/cairo_verifier_compiled_recursive_with_poseidon.json}"

# Prover settings.
STWO_PROOF_FORMAT="${STWO_PROOF_FORMAT:-json}"
STWO_VERIFY="${STWO_VERIFY:-true}"

# Aggregator config.
AGGREGATOR_CHAIN_ID="${AGGREGATOR_CHAIN_ID:-0x505249564154455f534e5f504f54435f5345504f4c4941}"
AGGREGATOR_FEE_TOKEN_ADDRESS="${AGGREGATOR_FEE_TOKEN_ADDRESS:-0x049d36570d4e46f48e99674bd3fcc84644ddd6b96f7c741b1562b82f9e004dc7}"
AGGREGATOR_FULL_OUTPUT="${AGGREGATOR_FULL_OUTPUT:-false}"
AGGREGATOR_DEBUG_MODE="${AGGREGATOR_DEBUG_MODE:-true}"

# Output root.
ARTIFACT_ROOT="${ARTIFACT_ROOT:-/Users/mohit/Desktop/karnot/on-prem-sharp/poc/artifacts}"
