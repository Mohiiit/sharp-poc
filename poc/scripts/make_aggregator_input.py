#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import Any, List, Optional


def to_hex(value: Any) -> str:
    if isinstance(value, str):
        value = value.strip()
        if value.startswith("0x"):
            return value
        if value.startswith("-"):
            raise ValueError(f"Unexpected negative felt string: {value}")
        return hex(int(value))
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"Unexpected negative felt int: {value}")
        return hex(value)
    raise TypeError(f"Unsupported felt type: {type(value)}")


def load_felts(path: Path) -> List[str]:
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise ValueError("Expected a JSON list of felts")
    return [to_hex(item) for item in data]


def main() -> None:
    parser = argparse.ArgumentParser(description="Create aggregator CLI input JSON.")
    parser.add_argument("--bootloader-output", required=True, help="Simple bootloader output JSON")
    parser.add_argument("--layout", required=True, help="Aggregator layout name")
    parser.add_argument("--cairo-pie-zip", required=True, help="Aggregator output Cairo PIE zip path")
    parser.add_argument("--da-path", required=True, help="DA blob output path")
    parser.add_argument("--chain-id", required=True, help="Chain ID felt (hex string)")
    parser.add_argument("--fee-token", required=True, help="Fee token address felt (hex string)")
    parser.add_argument("--full-output", default="false", help="full_output flag (true/false)")
    parser.add_argument("--debug-mode", default="true", help="debug_mode flag (true/false)")
    parser.add_argument("--public-keys", default=None, help="JSON array of public key felts (hex) or omit")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    bootloader_output = load_felts(Path(args.bootloader_output))
    full_output = args.full_output.lower() == "true"
    debug_mode = args.debug_mode.lower() == "true"

    public_keys: Optional[List[str]] = None
    if args.public_keys:
        public_keys = json.loads(args.public_keys)

    payload = {
        "layout": args.layout,
        "aggregator_input": {
            "bootloader_output": bootloader_output,
            "full_output": full_output,
            "da": {"Blob": str(Path(args.da_path))},
            "debug_mode": debug_mode,
            "fee_token_address": args.fee_token,
            "chain_id": args.chain_id,
            "public_keys": public_keys,
        },
        "cairo_pie_zip_path": str(Path(args.cairo_pie_zip)),
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
