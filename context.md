# On-Prem SHARP Context Document

This document captures the research and context for building an On-Premise SHARP (Shared Prover) system.

## Table of Contents
1. [Overview](#overview)
2. [Architecture Overview](#architecture-overview)
3. [Key Components](#key-components)
4. [The Recursion Tree](#the-recursion-tree)
5. [Detailed Component Descriptions](#detailed-component-descriptions)
6. [Provers: STWO vs STONE](#provers-stwo-vs-stone)
7. [Data Flow](#data-flow)
8. [Key Repositories](#key-repositories)
9. [Open Questions](#open-questions)
10. [References](#references)

---

## Overview

**On-Prem SHARP** is a service that will be used by the Orchestrator to aggregate multiple SNOS (Starknet OS) proofs into a single proof that can be verified on L1 (Ethereum).

### Key Goals
- Aggregate multiple SNOS cairoPIEs into a single proof
- Use recursive proving to build a tree of proofs
- Produce a final proof verifiable on L1

### Relationship with Orchestrator
- On-Prem SHARP is a **separate service** from the Orchestrator
- Orchestrator produces SNOS cairoPIEs (each can contain multiple blocks)
- On-Prem SHARP receives these cairoPIEs and handles all proving/aggregation

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ORCHESTRATOR                                    │
│                                                                             │
│   Madara (Sequential Mode) → Batch Blocks → SNOS → SNOS cairoPIEs          │
│                                                                             │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  │ SNOS cairoPIEs
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            ON-PREM SHARP                                    │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         BUCKET (Client-controlled)                   │   │
│  │                                                                      │   │
│  │   SNOS PIE 1    SNOS PIE 2    SNOS PIE 3    ...    SNOS PIE N      │   │
│  │                                                                      │   │
│  └─────────────────────────────────┬────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    APPLICATIVE SCHEDULER                             │   │
│  │                                                                      │   │
│  │   • "Imagines" the recursion tree shape                             │   │
│  │   • Sends nodes as offchain proving jobs                            │   │
│  │   • Manages tree construction until root is reached                 │   │
│  │                                                                      │   │
│  └─────────────────────────────────┬────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                       RECURSION TREE                                 │   │
│  │                                                                      │   │
│  │   Level 0 (Leaves): SNOS cairoPIEs                                  │   │
│  │          ↓                                                           │   │
│  │   Level 1+: Bootload → STWO Prove → Cairo Verify → Aggregate        │   │
│  │          ↓                                                           │   │
│  │   Root: Single aggregated proof                                     │   │
│  │                                                                      │   │
│  └─────────────────────────────────┬────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    FINAL AGGREGATION                                 │   │
│  │                                                                      │   │
│  │   Starknet Aggregator (Cairo PIE)                                   │   │
│  │          ↓                                                           │   │
│  │   Applicative Bootloader                                            │   │
│  │          ↓                                                           │   │
│  │   STONE Prover (final step only)                                    │   │
│  │          ↓                                                           │   │
│  │   FINAL PROOF                                                       │   │
│  │                                                                      │   │
│  └─────────────────────────────────┬────────────────────────────────────┘   │
│                                    │                                        │
└────────────────────────────────────┼────────────────────────────────────────┘
                                     │
                                     ▼
                          L1 On-Chain Verifier
```

---

## Key Components

### 1. Simple Bootloader
- A Cairo program that loads and executes other Cairo programs/PIEs
- Used at intermediate levels to concatenate outputs
- Provers can only prove **bootloaded** programs (not generic programs)
- Running bootloader on a cairoPIE produces a "bootloaded cairoPIE"

### 2. Starknet Aggregator
```
Input:  [(program_hash_i, output_i)]_{i=1}^n
Output: O'_{1->n}
```
- Verifies that each `program_hash` is indeed a valid SNOS program hash
- Computes the aggregated state transition: `output_1 → output_2 → ... → output_n`
- The actual aggregation logic lives here (not in Applicative Bootloader)

### 3. Applicative Bootloader
```
Input:  1) Recursive proof of multiple StarkNet OS jobs
        2) Cairo PIE of StarkNet Aggregator
        3) Cairo PIE of Cairo Verifier

Output: 1) SN_Aggregator_hash
        2) O'_{1->n} (Output of SN Aggregator)
```
- Packs output of multiple SNOS jobs into a single proof and state transition
- Internally runs:
  1. **Simple Bootloader** on Aggregator Cairo PIE
  2. **Unpacker Bootloader** on the recursive tree (from Applicative Scheduler hints)
  3. Compares Unpacker output `(P_1,O_1),...,(P_n,O_n)` with Aggregator's input
  4. Outputs Aggregator's hash and output

### 4. Applicative Scheduler
- Service that manages calls to Applicative Bootloader
- Creates the recursive tree structure
- Algorithm:
  ```
  1. "Imagine" the recursion tree shape for jobs in the list
  2. While there are "missing" nodes in the tree:
       - Send nodes as offchain jobs
       - If done:
           - got_root = true
           - Mark jobs as done
           - Send job with program = Applicative Bootloader(
               root + Aggregator Cairo PIE,
               hint = all children outputs
             )
  ```

### 5. Unpacker Bootloader
- Used within Applicative Bootloader
- Unpacks the recursive tree structure
- Extracts all leaf outputs (SNOS block outputs)

---

## The Recursion Tree

### Visual Representation

```
                                    ┌─────────────┐
                                    │  AR Final   │
                                    │  (Root)     │
                                    └──────┬──────┘
                                           │
                                    ┌──────┴──────┐
                                    │   Simple    │
                                    │ Bootloader  │
                                    │(concat out) │
                                    └──────┬──────┘
                           ┌───────────────┴───────────────┐
                           │                               │
                    ┌──────┴──────┐                 ┌──────┴──────┐
                    │   Simple    │                 │   Simple    │
                    │ Bootloader  │                 │ Bootloader  │
                    │(concat out) │                 │(concat out) │
                    └──────┬──────┘                 └──────┬──────┘
                     ┌─────┴─────┐                   ┌─────┴─────┐
                     │           │                   │           │
              ┌──────┴───┐ ┌─────┴────┐       ┌─────┴────┐ ┌─────┴────┐
              │  Proof   │ │  Proof   │       │  Proof   │ │  Proof   │
              │ Block 1  │ │ Block 2  │       │ Block 3  │ │ Block 4  │
              └──────┬───┘ └─────┬────┘       └─────┬────┘ └─────┬────┘
                     │           │                   │           │
              ┌──────┴───┐ ┌─────┴────┐       ┌─────┴────┐ ┌─────┴────┐
              │  SNOS    │ │  SNOS    │       │  SNOS    │ │  SNOS    │
              │ cairoPIE │ │ cairoPIE │       │ cairoPIE │ │ cairoPIE │
              └──────┬───┘ └─────┬────┘       └─────┬────┘ └─────┬────┘
                     │           │                   │           │
              ┌──────┴───┐ ┌─────┴────┐       ┌─────┴────┐ ┌─────┴────┐
              │ Block 1  │ │ Block 2  │       │ Block 3  │ │ Block 4  │
              └──────────┘ └──────────┘       └──────────┘ └──────────┘
```

### Tree Properties
- **Variable branching factor**: Client decides how many proofs to aggregate at each level
- **Leaves**: SNOS cairoPIEs (each can contain multiple blocks)
- **Intermediate nodes**: Simple Bootloader (concatenates outputs)
- **Root**: Aggregated into final proof via Applicative Bootloader

### SHARP Recursion Flow (from StarkWare)

```
Cairo Job → Proof of PIE → Cairo Verifier Job
                              ↓
              ┌───────────────┴───────────────┐
              ↓                               ↓
    Recursive Proof Jobs 1+2       Recursive Proof Jobs 3+4
              ↓                               ↓
              └───────────────┬───────────────┘
                              ↓
                     Cairo Verifier Job
                              ↓
                      Recursive Proof
                              ↓
                 Recursive Proof for Solidity
                              ↓
                  Solidity Verifier Contract (L1)
```

---

## Provers: STWO vs STONE

### Two Provers Available
| Prover | Description | Usage in On-Prem SHARP |
|--------|-------------|------------------------|
| **STWO** | New prover | Used throughout the recursion tree |
| **STONE** | Older prover | Used only at the final step |

### Why This Split?
- STWO is faster for intermediate proving
- STONE is needed for the final proof that goes to L1
- No STONE verifiers needed (verification happens on L1)

### Verifiers
- **STWO-Cairo Verifier**: Cairo program that verifies STWO proofs (used in recursion)
- **L1 Solidity Verifier**: Final on-chain verification

---

## Proving Utils Deep Dive

### Key Crates in proving-utils

| Crate | Purpose |
|-------|---------|
| `stwo_run_and_prove` | Runs Cairo program → STWO proof (with optional verification) |
| `cairo-program-runner` | Runs Cairo programs, produces cairoPIE or AIR inputs for Stone |
| `cairo-program-runner-lib` | Core library with hint processors for bootloaders/verifiers |
| `vm_runner` | Low-level VM execution utilities |

### stwo_run_and_prove Flow

```bash
cargo run -p stwo_run_and_prove -- \
  --program path/to/compiled_program.json \
  --proof_path proof.json \
  --verify  # Optional: verify the generated proof
```

**What it does:**
1. Runs the Cairo program with `cairo-vm`
2. Calls `stwo_cairo_adapter::adapter::adapt(&cairo_runner)` → `ProverInput`
3. Generates STWO proof via `stwo_cairo_prover::prover::create_and_serialize_proof`
4. Optionally verifies the proof (built-in STWO verification)

### cairo_program_runner Flow

```bash
cargo run -p cairo-program-runner --bin cairo_program_runner -- \
  --program path/to/compiled_program.json \
  --layout recursive_with_poseidon \
  --cairo_pie_output output.pie.zip
```

**For proof mode (Stone prover input):**
```bash
cargo run -p cairo-program-runner --bin cairo_program_runner -- \
  --program path/to/compiled_program.json \
  --layout recursive_with_poseidon \
  --proof_mode \
  --air_public_input air_public_input.json \
  --air_private_input air_private_input.json \
  --trace_file trace.bin \
  --memory_file memory.bin
```

### Available Cairo Verifiers (in resources)

| Verifier | Layout | Use Case |
|----------|--------|----------|
| `cairo_verifier_compiled_recursive.json` | recursive | Standard recursive proving |
| `cairo_verifier_compiled_recursive_with_poseidon.json` | recursive_with_poseidon | Recursive with Poseidon hash |
| `cairo_verifier_compiled_starknet.json` | starknet | Starknet-specific |
| `cairo_verifier_compiled_starknet_with_keccak.json` | starknet_with_keccak | Starknet with Keccak |
| `cairo_verifier_compiled_dynamic.json` | dynamic | Dynamic layout |

### Available Bootloaders (in resources)

| Bootloader | Purpose |
|------------|---------|
| `simple_bootloader_compiled.json` | Execute single cairoPIE, output hash |
| `bootloader_compiled.json` | Full bootloader with verification |
| `applicative_bootloader_compiled.json` | Final aggregation step |

### Input Types

```rust
// Simple Bootloader Input
SimpleBootloaderInput {
    fact_topologies_path: Option<PathBuf>,
    single_page: bool,
    tasks: Vec<TaskSpec>,  // CairoPiePath, RunProgramTask, or Cairo1Executable
}

// Full Bootloader Input
BootloaderInput {
    simple_bootloader_input: SimpleBootloaderInput,
    bootloader_config: BootloaderConfig,
    packed_outputs: Vec<PackedOutput>,
}

// Applicative Bootloader Input
ApplicativeBootloaderInput {
    bootloader_input: BootloaderInput,
    aggregator_task: TaskSpec,  // The Starknet Aggregator
}

// Cairo Verifier Input
CairoVerifierInput {
    proof: HashMap<String, serde_json::Value>,  // The proof to verify
}
```

### How Cairo Verifier Works in Recursion

1. **Generate proof** with STWO prover
2. **Run Cairo Verifier** program with the proof as input
3. The verifier outputs `(program_hash, output_hash)` - this becomes input for next level
4. **Bootload** the verifier output to create next cairoPIE
5. **Repeat** until tree collapses to single root

---

## Data Flow

### Step-by-Step Flow

```
1. ORCHESTRATOR
   ├── Madara produces blocks (sequential mode)
   ├── Blocks are batched
   ├── SNOS processes batches
   └── Output: SNOS cairoPIEs (each may contain multiple blocks)

2. ON-PREM SHARP: BUCKET CREATION
   ├── Client opens a bucket (gets bucket_id)
   ├── SNOS cairoPIEs are added to bucket
   └── Client closes bucket when ready

3. ON-PREM SHARP: BOOTLOADING
   ├── Each SNOS cairoPIE is bootloaded (Simple Bootloader)
   └── Output: Bootloaded cairoPIEs (required for proving)

4. ON-PREM SHARP: PROVING (STWO)
   ├── Each bootloaded cairoPIE → STWO prover → Proof
   └── Output: Individual proofs for each SNOS job

5. ON-PREM SHARP: RECURSIVE AGGREGATION
   ├── Applicative Scheduler builds tree structure
   ├── Proofs are aggregated in pairs/groups
   │   └── Simple Bootloader (concat output mode)
   ├── Each aggregation: Bootload → STWO Prove → Verify
   └── Continue until single root proof

6. ON-PREM SHARP: FINAL AGGREGATION
   ├── Starknet Aggregator (validates SNOS hashes, computes state transition)
   ├── Applicative Bootloader (packs everything)
   │   ├── Runs Simple Bootloader on Aggregator
   │   ├── Runs Unpacker Bootloader on recursive tree
   │   ├── Compares outputs with Aggregator input
   │   └── Outputs: Aggregator hash + aggregated state O'_{1->n}
   └── STONE prover (final step)

7. OUTPUT
   └── Final proof → L1 On-Chain Verifier
```

---

## Key Repositories

### Local Repositories

| Repository | Path | Purpose |
|------------|------|---------|
| SNOS | `/Users/mohit/Desktop/karnot/snos/` | Generates cairoPIEs for block state transitions |
| Proving Utils | `/Users/mohit/Desktop/karnot/proving-utils/` | Bootloader hints, Cairo program runner |
| Cairo Bootloader | `/Users/mohit/Desktop/karnot/cairo-bootloader/` | Bootloader implementation |
| Madara Orchestrator | `/Users/mohit/Desktop/karnot/madara/orchestrator/` | Coordinates the pipeline |

### External Dependencies (from StarkWare)
- **Starknet Aggregator**: Cairo program for state aggregation
- **Applicative Bootloader**: Cairo program for final packing
- **STONE Prover**: Open source, final proving step
- **STWO Prover**: Newer prover for intermediate steps

---

## Open Questions

### For v0 POC
1. **Service API**: How will Orchestrator communicate with On-Prem SHARP? (REST/gRPC/MQ - TBD)
2. **Verification checkpoints**: Verify at every recursion level or only at specific points?
3. **STONE version**: Which version to target?
4. **POC scope**: Full recursive aggregation or simplified pipeline?

### Design Decisions (v0)
- Bucket open/close is **client-controlled**
- Tree branching factor is **variable** (client decides)
- POC will use **scripts** before direct code implementation

---

## POC Implementation Details

### Goal
Take 2 SNOS cairoPIEs and produce a single proof that can be verified on L1.

### Components Located

#### 1. Starknet Aggregator (in sequencer repo)

**Location**: `/Users/mohit/Desktop/karnot/sequencer/crates/starknet_os/src/runner.rs`

```rust
use apollo_starknet_os_program::{AGGREGATOR_PROGRAM, OS_PROGRAM};

pub fn run_aggregator(
    layout: LayoutName,
    aggregator_input: AggregatorInput,
) -> Result<StarknetAggregatorRunnerOutput, StarknetOsError>
```

**AggregatorInput** (from `aggregator_hint_processor.rs`):
```rust
pub struct AggregatorInput {
    pub bootloader_output: Option<Vec<Felt>>,  // Output from bootloader
    pub full_output: bool,
    pub da: DataAvailability,  // Blob(PathBuf) or CallData
    pub debug_mode: bool,
    pub fee_token_address: Felt,
    pub chain_id: Felt,
    pub public_keys: Option<Vec<Felt>>,
}
```

#### 2. Applicative Bootloader (in proving-utils)

**Location**: `/Users/mohit/Desktop/karnot/proving-utils/crates/cairo-program-runner-lib/resources/compiled_programs/bootloaders/applicative_bootloader_compiled.json`

**Input Structure** (from `types.rs`):
```rust
pub struct ApplicativeBootloaderInput {
    pub bootloader_input: BootloaderInput,
    pub aggregator_task: TaskSpec,  // The Starknet Aggregator task
}

pub struct BootloaderInput {
    pub simple_bootloader_input: SimpleBootloaderInput,
    pub bootloader_config: BootloaderConfig,
    pub packed_outputs: Vec<PackedOutput>,
}

pub struct BootloaderConfig {
    pub supported_simple_bootloader_hash_list: Vec<Felt252>,
    pub applicative_bootloader_program_hash: Felt252,
    pub supported_cairo_verifier_program_hashes: Vec<Felt252>,
}
```

#### 3. Simple Bootloader Usage Example

**Location**: `/Users/mohit/Desktop/karnot/proving-utils/crates/cairo-program-runner-lib/examples/run_program.rs`

```rust
// Load simple bootloader
let simple_bootloader_program = Program::from_file(
    "resources/compiled_programs/bootloaders/simple_bootloader_compiled.json",
    Some("main")
)?;

// Input format (JSON)
let program_input = r#"{
    "tasks": [
      {
        "path": "/path/to/program.json",  // Or "type": "CairoPiePath" for PIEs
        "program_hash_function": "pedersen",
        "type": "RunProgramTask"
      }
    ],
    "single_page": true
}"#;

// Run with proof mode
let cairo_run_config = RunMode::Proof {
    layout: LayoutName::starknet_with_keccak,
    dynamic_layout_params: None,
    disable_trace_padding: false,
    relocate_mem: true,
}.create_config();

let mut runner = cairo_run_program(
    &simple_bootloader_program,
    Some(program_input),
    cairo_run_config,
)?;
```

#### 4. Task Types for Bootloader Input

```json
// For Cairo PIE files
{
    "type": "CairoPiePath",
    "path": "/path/to/cairo.pie.zip",
    "program_hash_function": "pedersen"
}

// For Cairo programs
{
    "type": "RunProgramTask",
    "path": "/path/to/compiled_program.json",
    "program_hash_function": "pedersen"
}
```

### POC Flow (Simplified for 2 cairoPIEs)

```
Step 1: Generate SNOS cairoPIEs
─────────────────────────────────
   Block A → SNOS → cairoPIE_A
   Block B → SNOS → cairoPIE_B

Step 2: Bootload each cairoPIE
──────────────────────────────
   cairoPIE_A → Simple Bootloader → bootloaded_cairoPIE_A
   cairoPIE_B → Simple Bootloader → bootloaded_cairoPIE_B

Step 3: Generate STWO proofs
────────────────────────────
   bootloaded_cairoPIE_A → STWO Prover → proof_A
   bootloaded_cairoPIE_B → STWO Prover → proof_B

Step 4: Run Cairo Verifier on each proof
────────────────────────────────────────
   proof_A → Cairo Verifier (Cairo program) → verified_output_A
   proof_B → Cairo Verifier (Cairo program) → verified_output_B

Step 5: Aggregate verified outputs
──────────────────────────────────
   [verified_output_A, verified_output_B] → Starknet Aggregator → aggregated_state

Step 6: Run Applicative Bootloader
──────────────────────────────────
   aggregated_state → Applicative Bootloader → final_cairoPIE

Step 7: Final proof (STONE)
───────────────────────────
   final_cairoPIE → STONE Prover → final_proof

Step 8: L1 Verification
───────────────────────
   final_proof → L1 Verifier Contract
```

### Key Commands

**Run Simple Bootloader with cairoPIE:**
```bash
cargo run -p cairo-program-runner --bin cairo_program_runner -- \
  --program /path/to/simple_bootloader_compiled.json \
  --program_input /path/to/bootloader_input.json \
  --layout starknet_with_keccak \
  --cairo_pie_output bootloaded.pie.zip
```

**Generate STWO proof:**
```bash
cargo run -p stwo_run_and_prove -- \
  --program /path/to/bootloaded_program.json \
  --proof_path proof.json \
  --verify
```

**Run VM for STWO prover input:**
```bash
cargo run -p vm_runner -- \
  --program /path/to/program.json \
  --layout all_cairo_stwo \
  --output_execution_resources_path resources.json \
  --output_prover_input_path prover_input.json
```

---

## References

### Documentation
- [ZK Security - Cairo Bootloader](https://zksecurity.github.io/stark-book/cairo/bootloader.html)
- [Cairo Paper](https://eprint.iacr.org/2021/1063)
- [Starknet OS Code](https://github.com/starkware-libs/cairo-lang/blob/master/src/starkware/starknet/core/os/os.cairo)

### Local Files
- Applicative Recursion Diagram: `/Users/mohit/Desktop/karnot-vault/Excalidraw/applicative recursion v1.png`
- SNOS Walkthrough: `/Users/mohit/Desktop/karnot/snos/walkthrough.md`
- Orchestrator Flow: `/Users/mohit/Desktop/karnot/madara/docs/orchestrator_da_sequencer_diagram.txt`
- Sequencer Aggregator: `/Users/mohit/Desktop/karnot/sequencer/crates/starknet_os/src/runner.rs`
- Simple Bootloader Example: `/Users/mohit/Desktop/karnot/proving-utils/crates/cairo-program-runner-lib/examples/run_program.rs`

---

## Glossary

| Term | Definition |
|------|------------|
| **cairoPIE** | Cairo Position Independent Executable - output of Cairo VM execution |
| **SNOS** | Starknet Operating System - proves block state transitions |
| **Bootloader** | Cairo program that loads/executes other programs provably |
| **SHARP** | Shared Prover - system for batched proof generation |
| **STWO** | New STARK prover (used for intermediate proving) |
| **STONE** | Older STARK prover (used for final proof) |
| **Applicative Recursion** | Process of aggregating proofs into a tree structure |
| **Bucket** | Container for multiple SNOS jobs to be aggregated together |
