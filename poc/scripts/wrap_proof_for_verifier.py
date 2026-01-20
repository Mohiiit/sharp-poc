#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Wrap STWO proof for Cairo verifier input.")
    parser.add_argument("--proof", required=True, help="Proof JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    proof_path = Path(args.proof)
    proof = json.loads(proof_path.read_text())

    payload = {"proof": proof}
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
