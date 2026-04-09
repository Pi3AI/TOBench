#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def extract_required_params(input_schema):
    if not isinstance(input_schema, dict):
        return []
    required = input_schema.get("required", [])
    return required if isinstance(required, list) else []


def convert_mcp_details_to_brief(input_path: Path, output_path: Path) -> int:
    count = 0

    with input_path.open("r", encoding="utf-8") as fin, output_path.open("w", encoding="utf-8") as fout:
        for line_no, line in enumerate(fin, 1):
            line = line.strip()
            if not line:
                continue

            try:
                data = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {line_no}: {exc}") from exc

            tools = []
            for tool in data.get("tools", []):
                tools.append(
                    {
                        "name": tool.get("name", ""),
                        "input_schema": extract_required_params(tool.get("input_schema", {})),
                    }
                )

            brief = {
                "server_name": data.get("server_name", ""),
                "tools": tools,
            }
            fout.write(json.dumps(brief, ensure_ascii=False) + "\n")
            count += 1

    return count


def parse_args():
    parser = argparse.ArgumentParser(
        description="Extract MCP brief info from mcp_details_summary.json(JSONL)."
    )
    parser.add_argument(
        "--input",
        default="./pipeline/distill/config/mcp_details_summary.json",
        help="Input JSONL path for MCP details.",
    )
    parser.add_argument(
        "--output",
        default="./pipeline/distill/config/mcp_brief.json",
        help="Output JSONL path for MCP brief.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = convert_mcp_details_to_brief(input_path=input_path, output_path=output_path)
    print(f"[Done] Extracted {count} servers -> {output_path}")


if __name__ == "__main__":
    main()
