#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Create simple bootloader input JSON.")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--pie", action="append", required=True, help="Cairo PIE zip path")
    parser.add_argument("--hash", default="pedersen", help="Program hash function")
    parser.add_argument("--single-page", action="store_true", help="Use single page output")
    parser.add_argument("--fact-topologies-path", default=None, help="Fact topologies output path")
    args = parser.parse_args()

    tasks = []
    for pie in args.pie:
        tasks.append(
            {
                "type": "CairoPiePath",
                "path": str(Path(pie)),
                "program_hash_function": args.hash,
            }
        )

    payload = {
        "tasks": tasks,
        "single_page": bool(args.single_page),
        "fact_topologies_path": args.fact_topologies_path,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
