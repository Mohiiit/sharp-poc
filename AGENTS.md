# Agent Guide (SSH Server)

This repo is the on-prem SHARP POC scaffold. Use this guide to continue work on the SSH server.

## Repository Location (Server)
- `/home/ubuntu/on-prem-sharp`

## Current Context
- See `AGENTS_CONTEXT.md` for full POC status and artifact pointers.

## Source Repos (Canonical Remotes)
- proving-utils: `https://github.com/starkware-libs/proving-utils.git`
- snos (feature/0.14.1): `https://github.com/keep-starknet-strange/snos.git`
- sequencer (v0.14.1-alpha.0 tag): `https://github.com/karnotxyz/sequencer`
- aggregator-poc: `https://github.com/Mohiiit/aggregator-poc.git`

## Phase Workflow (Recommended)
Each phase is independent and reuses outputs from previous phases. Avoid rerunning earlier phases unless their outputs are invalidated.

Phase scripts:
- Phase 1: `poc/scripts/phase1_pies.sh`
- Phase 2: `poc/scripts/phase2_simple_bootloader.sh`
- Phase 3: `poc/scripts/phase3_stwo_proofs.sh`
- Phase 4: `poc/scripts/phase4_cairo_verifier.sh`
- Phase 5: `poc/scripts/phase5_aggregator.sh`
- Run all: `poc/scripts/run_all.sh`

### Use Existing Artifacts
Pin a run with `RUN_ID` (recommended):
```bash
RUN_ID=20260117-165719 ./poc/scripts/phase3_stwo_proofs.sh
```
If `RUN_ID` is unset, scripts default to `poc/artifacts/latest`.

### Pre-generated 0.14.1 PIEs
If you want to reuse 0.14.1 PIEs:
```bash
SKIP_PIE=true \
PREGEN_PIE_A=/path/to/cairo_pie_block_1_snos.zip \
PREGEN_PIE_B=/path/to/cairo_pie_block_2_snos.zip \
./poc/scripts/phase1_pies.sh
```

## Environment Config
- Defaults are in `poc/config/env.sh` (RPC, layouts, verifier program, STWO proof format, etc.)
- Update layouts or verifier selection here before rerunning phases.

## Setup (Server)
- Setup script: `/home/ubuntu/setup.sh`
- Run it if missing deps: `bash /home/ubuntu/setup.sh`

## Known Gaps
- Applicative Bootloader input (BootloaderConfig hashes + packed_outputs) is not implemented yet
- Final STONE proof handoff is TODO

## Next Step (if continuing)
- Resume from Phase 3 with the latest run ID:
```bash
RUN_ID=20260117-165719 ./poc/scripts/phase3_stwo_proofs.sh
```
