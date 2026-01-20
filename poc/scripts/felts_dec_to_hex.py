#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import Any


def to_hex(value: Any) -> str:
    if isinstance(value, str):
        value = value.strip()
        if value.startswith("0x"):
            return value
        if value.startswith("-"):
            # Felt values should not be negative in our use case.
            raise ValueError(f"Unexpected negative felt string: {value}")
        return hex(int(value))
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"Unexpected negative felt int: {value}")
        return hex(value)
    raise TypeError(f"Unsupported felt type: {type(value)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert JSON array of decimal felts to hex.")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    in_path = Path(args.input)
    data = json.loads(in_path.read_text())
    if not isinstance(data, list):
        raise ValueError("Expected a JSON list of felts")

    converted = [to_hex(item) for item in data]

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(converted, indent=2))


if __name__ == "__main__":
    main()
