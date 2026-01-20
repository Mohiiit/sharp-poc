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
- Latest run id: `20260117-165719`
- Phase 1: completed (pre-generated 0.14.1 PIEs copied)
- Phase 2: completed (simple bootloader output created)
- Phase 3: started previously, aborted before proofs completed
- Phase 4/5: not yet run

Artifacts:
- `poc/artifacts/20260117-165719/pies/pie_a.zip`
- `poc/artifacts/20260117-165719/pies/pie_b.zip`
- `poc/artifacts/20260117-165719/bootloader/simple_bootloader_output_both.json`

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
Use pre-generated Cairo PIEs (0.14.1) when desired. Provide absolute paths via env:
- `PREGEN_PIE_A=/path/to/cairo_pie_block_1_snos.zip`
- `PREGEN_PIE_B=/path/to/cairo_pie_block_2_snos.zip`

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
- STWO proof format default `json`

## Known Gaps / TODOs
- Applicative Bootloader input (BootloaderConfig hashes + packed_outputs)
- Final Stone proof handoff

## SSH Migration Notes
Keep server connection details in a private channel; avoid committing host/IP or key paths.
