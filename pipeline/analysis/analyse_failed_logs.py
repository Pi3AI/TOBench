#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path
from typing import Iterable

from openai import OpenAI

from configs.global_configs import global_configs
from pipeline.analysis.prompt import ERROR_ANALYSIS_SYSTEM_PROMPT


def iter_jsonl_records(jsonl_path: Path) -> Iterable[dict]:
    with jsonl_path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_no} in {jsonl_path}: {exc}"
                ) from exc


def build_input_payload(record: dict) -> str:
    payload = {
        "category": record.get("category", ""),
        "task": record.get("task", ""),
        "trajectory": record.get("trajectory", {}),
        "evaluation_logs": record.get("evaluation_logs", ""),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def analyze_single_record(client: OpenAI, record: dict) -> str:
    user_content = build_input_payload(record)
    system_prompt = ERROR_ANALYSIS_SYSTEM_PROMPT.format(tool_logs=user_content)

    response = client.chat.completions.create(
        model=global_configs["user_llm"],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Please output the final JSON array only."},
        ],
        temperature=0.0,
        reasoning_effort="high"
    )

    return (response.choices[0].message.content or "").strip()


def parse_error_analysis(llm_output: str) -> list:
    content = llm_output.strip()

    candidates = [content]

    fenced_blocks = re.findall(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.DOTALL)
    candidates.extend(block.strip() for block in fenced_blocks if block.strip())

    first_bracket = content.find("[")
    last_bracket = content.rfind("]")
    if first_bracket != -1 and last_bracket != -1 and first_bracket < last_bracket:
        candidates.append(content[first_bracket : last_bracket + 1].strip())

    seen = set()
    unique_candidates = []
    for candidate in candidates:
        if candidate and candidate not in seen:
            unique_candidates.append(candidate)
            seen.add(candidate)

    for candidate in unique_candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue

        if isinstance(parsed, list):
            return parsed

        return [
            {
                "error_type": "FormatError",
                "error_source": "LLM Output",
                "error_analysis": "LLM output is not a JSON array",
                "raw_output": parsed,
            }
        ]

    return [
        {
            "error_type": "ParseError",
            "error_source": "LLM Output",
            "error_analysis": llm_output,
        }
    ]


def append_record(output_path: Path, record: dict) -> None:
    with output_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze all failed-task logs with LLM")
    parser.add_argument(
        "--input_jsonl",
        default="/storage/liuzq/TOBench/results/kimik25_analysis.jsonl",
        help="Path to parsed analysis jsonl file",
    )
    parser.add_argument(
        "--output_jsonl",
        default="",
        help="Path to output jsonl. Defaults to <input_stem>_error_analysis.jsonl",
    )
    args = parser.parse_args()

    jsonl_path = Path(args.input_jsonl)
    output_path = Path(args.output_jsonl) if args.output_jsonl else jsonl_path.with_name(
        f"{jsonl_path.stem}_error_analysis.jsonl"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("", encoding="utf-8")

    client = OpenAI(
        api_key=global_configs["user_llm_key"],
        base_url=global_configs["user_llm_url"],
    )

    total_count = 0
    success_count = 0

    for idx, record in enumerate(iter_jsonl_records(jsonl_path)):
        total_count += 1
        print(
            f"[{idx}] Processing category={record.get('category', '')}, task={record.get('task', '')}"
        )
        try:
            llm_output = analyze_single_record(client, record)
            record["error_analysis"] = parse_error_analysis(llm_output)
            append_record(output_path, record)
            success_count += 1
        except Exception as exc:
            failed_record = dict(record)
            failed_record["error_analysis"] = [
                {
                    "error_type": "RuntimeError",
                    "error_source": "analyse_failed_logs.py",
                    "error_analysis": str(exc),
                }
            ]
            append_record(output_path, failed_record)
            print(f"[{idx}] Failed: {exc}")

    print(
        f"Done. Processed {total_count} records, success {success_count}, output: {output_path}"
    )


if __name__ == "__main__":
    main()
