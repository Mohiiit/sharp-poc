# On-Prem SHARP POC Context (For Future Agents)

## Overview
This repo is a POC scaffold for an on-prem SHARP pipeline:
1) SNOS Cairo PIE generation (one block per PIE)
2) Simple Bootloader over PIEs
3) STWO proofs per PIE (run `stwo_run_and_prove` on simple bootloader)
4) Cairo verifier on each STWO proof
5) Starknet Aggregator (using sequencer CLI)
6) Applicative bootloader + Stone handoff (TODO)

## Current Status (Latest Run)
- Latest run id: `20260120-1015`
- Phase 1: completed (pre-generated 0.14.1 PIEs copied)
- Phase 2.1: completed (simple bootloader per PIE -> STWO proof in cairo-serde)
- Phase 2.2: completed (Cairo1 verifier task over each proof -> verifier PIEs)
- Phase 3: pending (bootload two verifier PIEs in one run -> STWO proof/output)
- Phase 4/5: not yet run

Artifacts (key):
- `poc/artifacts/20260120-1015/pies/pie_a.zip`
- `poc/artifacts/20260120-1015/pies/pie_b.zip`
- `poc/artifacts/20260120-1015/proofs/pie_a_proof_cairo_serde.json`
- `poc/artifacts/20260120-1015/proofs/pie_b_proof_cairo_serde.json`
- `poc/artifacts/20260120-1015/verifier/verifier_task_pie_a.zip`
- `poc/artifacts/20260120-1015/verifier/verifier_task_pie_b.zip`
- `poc/artifacts/20260120-1015/bootloader/simple_bootloader_input_verifier_pies.json`

## Phase Scripts
Run individual phases (reuse prior outputs):
- `poc/scripts/phase1_pies.sh`
- `poc/scripts/phase2_simple_bootloader.sh`
- `poc/scripts/phase3_stwo_proofs.sh`
- `poc/scripts/phase4_cairo_verifier.sh`
- `poc/scripts/phase5_aggregator.sh`
- `poc/scripts/run_all.sh` runs all phases in order

Use `RUN_ID` to pin a run and avoid redoing earlier phases.

## Pre-generated 0.14.1 PIEs
Use pre-generated Cairo PIEs (0.14.1) when desired:
- `/home/ubuntu/on-prem-sharp/poc/artifacts/sepolia-0.14.1/cairo_pie_block_2934726.zip`
- `/home/ubuntu/on-prem-sharp/poc/artifacts/sepolia-0.14.1/cairo_pie_block_2934727.zip`

Example:
```bash
SKIP_PIE=true \
PREGEN_PIE_A=/path/to/cairo_pie_block_1_snos.zip \
PREGEN_PIE_B=/path/to/cairo_pie_block_2_snos.zip \
./poc/scripts/phase1_pies.sh
```

## Environment Defaults
See `poc/config/env.sh` for:
- RPC URL, network
- Layouts (bootloader default currently `all_cairo`)
- Verifier program default `cairo_verifier_compiled_recursive_with_poseidon.json`
- STWO proof format default `json` (cairo-serde used for Cairo1 verifier task inputs)

## Known Gaps / TODOs
- Applicative Bootloader input (BootloaderConfig hashes + packed_outputs)
- Final Stone proof handoff

## Cairo1 Verifier Build
- Cairo1 verifier compiled at: `/home/ubuntu/stwo-cairo/stwo_cairo_verifier/compiled_cairo_verifier.json`
- Cairo corelib symlinked: `/home/ubuntu/stwo-cairo/stwo_cairo_verifier/corelib` -> `/home/ubuntu/cairo/corelib`

## SSH Migration Notes
Keep server connection details in a private channel; avoid committing host/IP or key paths.
