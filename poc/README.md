# On-Prem SHARP POC Workflow (Phase 0)

This folder contains the initial POC workflow scripts to generate two SNOS Cairo PIEs, prove them with STWO, verify proofs with the Cairo verifier, and run the Starknet Aggregator to produce an aggregator Cairo PIE.

The final Applicative Bootloader + STONE steps are placeholders and need to be wired once we confirm the packed outputs / bootloader config details.

## Quick Start

```bash
./poc/scripts/run_poc.sh
```

Override defaults via environment variables (see `poc/config/env.sh`). Example:

```bash
SNOS_RPC_URL="https://your-rpc" \
BLOCK_A=123 \
BLOCK_B=124 \
./poc/scripts/run_poc.sh
```

Use pre-generated PIEs (skips SNOS generation):

```bash
SKIP_PIE=true \
PREGEN_PIE_A="/path/to/pie_a.zip" \
PREGEN_PIE_B="/path/to/pie_b.zip" \
./poc/scripts/run_poc.sh

## Phase Scripts

Each phase can be run independently and will reuse the latest run output unless you set `RUN_ID`.

- Phase 1 (PIEs): `./poc/scripts/phase1_pies.sh`
- Phase 2 (simple bootloader): `./poc/scripts/phase2_simple_bootloader.sh`
- Phase 3 (STWO proofs): `./poc/scripts/phase3_stwo_proofs.sh`
- Phase 4 (Cairo verifier): `./poc/scripts/phase4_cairo_verifier.sh`
- Phase 5 (aggregator): `./poc/scripts/phase5_aggregator.sh`

Run all phases with a single `RUN_ID`:

```bash
RUN_ID=run_001 ./poc/scripts/run_all.sh
```
```

## Artifacts

Each run writes to `poc/artifacts/<timestamp>/` and updates `poc/artifacts/latest`.

- `pies/`: SNOS PIEs (one block per PIE)
- `bootloader/`: simple bootloader inputs/outputs
- `proofs/`: STWO proofs and per-PIE bootloader outputs
- `verifier/`: Cairo verifier inputs/outputs for each proof
- `aggregator/`: aggregator input/output + aggregator Cairo PIE
- `final/`: reserved for applicative bootloader and Stone inputs

## Current Assumptions

- STWO proofs are emitted in `Json` format and wrapped as `{ "proof": ... }` for the Cairo verifier.
- The Cairo verifier program used is `cairo_verifier_compiled_recursive_with_poseidon.json` with layout `recursive_with_poseidon`.
- Aggregator input `bootloader_output` is the *simple bootloader output* over the two SNOS PIEs.
- No public keys are supplied to the aggregator (`public_keys = null`).

## Known Gaps / TODOs

1. Applicative Bootloader input construction:
   - Need `BootloaderConfig` hashes for:
     - supported simple bootloader hash list
     - supported Cairo verifier program hash list
     - applicative bootloader program hash
   - Need `packed_outputs` layout that matches the recursion tree (2 leaves).
2. Decide how verifier outputs are fed into the recursion tree and unpacked by the bootloader.
3. Final Cairo PIE output that will be handed to the Stone prover (off-machine).

## Helper Tools

- `poc/tools/program_hash`: tiny CLI to compute program hashes for compiled Cairo programs.
  - Build/run example:
    ```bash
    cargo run --manifest-path poc/tools/program_hash/Cargo.toml -- \\
      --program /path/to/compiled.json \\
      --hash pedersen
    ```

The TODOs are flagged in `poc/scripts/run_poc.sh`.

## Slack Listener

Two-way Slack command bridge that reads messages from a channel and executes them as shell commands.

```bash
export SLACK_BOT_TOKEN="xoxb-***"
export SLACK_CHANNEL_ID="C0A8RQQUER1"
python3 /home/ubuntu/on-prem-sharp/poc/tools/slack_listener.py
```

Optional environment variables:
- `SLACK_REPLY_IN_THREAD=true` (default: true)
- `SLACK_POLL_INTERVAL=2`
- `SLACK_COMMAND_TIMEOUT=3600`
- `SLACK_COMMAND_WORKDIR=/home/ubuntu/on-prem-sharp`
- `SLACK_STATE_FILE=/tmp/slack_listener_state.json`
- `SLACK_LOG_FILE=/tmp/slack_instructions.log`
- `SLACK_EXECUTE_COMMANDS=false` (default: false)
- `SLACK_USE_TMUX=true` (default: true)
- `SLACK_ACK_INSTRUCTIONS=true` (default: true)

## Slack Executor (log watcher)

Polls the instruction log and executes commands automatically, reporting results to Slack.

```bash
export SLACK_BOT_TOKEN="xoxb-***"
export SLACK_CHANNEL_ID="C0A8RQQUER1"
python3 /home/ubuntu/on-prem-sharp/poc/tools/slack_executor.py
```

Optional environment variables:
- `SLACK_LOG_FILE=/tmp/slack_instructions.log`
- `SLACK_EXECUTOR_STATE_FILE=/tmp/slack_executor_state.json`
- `SLACK_POLL_INTERVAL=2`
- `SLACK_COMMAND_TIMEOUT=3600`
- `SLACK_COMMAND_WORKDIR=/home/ubuntu/on-prem-sharp`
- `SLACK_EXECUTOR_USE_TMUX=true` (default: true)
