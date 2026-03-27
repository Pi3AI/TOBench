#!/usr/bin/env python3
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

MODELS = [
    "qwen35",
    "kimik25",
    "minimax",
    "glm46v",
    "gemini3pro",
    "gemini31pro",
    "gpt52",
    "gpt5",
    "gpt4o",
    "opus46",
    "sonnet46",
    "haiku45",
    "Qwen3_VL_2B",
    "Qwen3_VL_4B",
    "Qwen3_VL_8B",
    "Qwen3_VL_30B",
    "Qwen3_VL_30B_A3B_Thinking",
]

CATEGORY_TO_SUBCATEGORIES = {
    "Tool Call Error": {
        "Wrong Tool Selection",
        "Missing Essential Tool",
        "Tool Planning Error",
        "Exception Handling Failure",
        "Hallucinated Tool",
    },
    "Tool Parameter Error": {
        "Parameter Type Error",
        "Parameter Range Error",
        "Parameter Object Selection Error",
        "Missing Parameter",
        "Hallucinated Parameter",
    },
    "Multimodal Capability Deficit": {
        "Fine-grained Perception",
        "Visual-Spatial Understanding",
        "Video Temporal Relationship Understanding",
        "Cross-modal Information Fusion",
        "Multimodal Hallucination",
    },
    "Self-Verification Failure": {
        "No Verification",
        "Pseudo-Verification",
        "Incomplete Verification",
    },
    "Non-Agent Error": {
        "False Positive on Error Trajectory",
        "MCP Issue",
        "Agent Base Model Issue",
    },
}


def iter_jsonl_records(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in {path} line {line_no}: {exc}") from exc


def _extract_json_candidates(text: str) -> List[str]:
    content = text.strip()
    if not content:
        return []

    candidates = [content]
    fenced_blocks = re.findall(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.DOTALL)
    candidates.extend(block.strip() for block in fenced_blocks if block.strip())

    left = content.find("[")
    right = content.rfind("]")
    if left != -1 and right != -1 and left < right:
        candidates.append(content[left : right + 1].strip())

    uniq = []
    seen = set()
    for c in candidates:
        if c and c not in seen:
            uniq.append(c)
            seen.add(c)
    return uniq


def _parse_nested_error_array(text: str) -> List[dict]:
    for candidate in _extract_json_candidates(text):
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
    return []


def _normalize_error_item(item: dict) -> Tuple[str, str]:
    category = (
        item.get("Error_Category")
        or item.get("error_category")
        or item.get("error_type")
        or "Unknown"
    )
    subcategory = (
        item.get("Error_Subcategory")
        or item.get("error_subcategory")
        or item.get("error_subtype")
        or item.get("error_source")
        or "Unknown"
    )
    return str(category).strip() or "Unknown", str(subcategory).strip() or "Unknown"


def iter_error_items(record: dict) -> Iterable[dict]:
    errors = record.get("error_analysis", [])
    if not isinstance(errors, list):
        return

    for item in errors:
        if not isinstance(item, dict):
            continue

        if "Error_Category" in item or "error_category" in item:
            yield item
            continue

        if item.get("error_type") == "ParseError":
            nested = _parse_nested_error_array(str(item.get("error_analysis", "")))
            if nested:
                for nested_item in nested:
                    yield nested_item
                continue

        yield item


def summarize_model_file(path: Path) -> dict:
    category_counter = Counter()
    subcategory_counter = Counter()
    category_subcategory_counter = defaultdict(Counter)

    task_count = 0
    task_with_errors = 0
    parsed_error_items = 0

    for record in iter_jsonl_records(path):
        task_count += 1
        had_error = False

        for item in iter_error_items(record):
            had_error = True
            parsed_error_items += 1
            category, subcategory = _normalize_error_item(item)
            category_counter[category] += 1
            subcategory_counter[subcategory] += 1
            category_subcategory_counter[category][subcategory] += 1

        if had_error:
            task_with_errors += 1

    return {
        "task_count": task_count,
        "task_with_error_analysis": task_with_errors,
        "error_item_count": parsed_error_items,
        "by_category": dict(category_counter),
        "by_subcategory": dict(subcategory_counter),
        "by_category_and_subcategory": {
            category: dict(sub_counter)
            for category, sub_counter in category_subcategory_counter.items()
        },
    }


def ensure_prompt_taxonomy(summary: dict) -> dict:
    taxonomy_summary = {}
    detailed = summary["by_category_and_subcategory"]

    for category, subcategories in CATEGORY_TO_SUBCATEGORIES.items():
        category_data = {}
        current = detailed.get(category, {})
        for sub in sorted(subcategories):
            category_data[sub] = int(current.get(sub, 0))
        taxonomy_summary[category] = category_data

    return taxonomy_summary


def print_model_report(model: str, result: dict) -> None:
    print(f"\n=== {model} ===")
    print(
        "tasks="
        f"{result['task_count']}, "
        f"tasks_with_error_analysis={result['task_with_error_analysis']}, "
        f"error_items={result['error_item_count']}"
    )

    taxonomy_summary = result["taxonomy_counts"]
    for category, sub_dict in taxonomy_summary.items():
        category_total = sum(sub_dict.values())
        print(f"- {category}: {category_total}")
        for sub, count in sub_dict.items():
            if count > 0:
                print(f"  - {sub}: {count}")



def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize error category/subcategory statistics for model analysis output JSONL files"
    )
    parser.add_argument(
        "--outputs_dir",
        default="./outputs",
        help="Directory containing <model>_analysis_output.jsonl",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        default=MODELS,
        help="Model prefixes to summarize",
    )
    parser.add_argument(
        "--save_json",
        default="",
        help="Optional path to save summary JSON",
    )
    args = parser.parse_args()

    outputs_dir = Path(args.outputs_dir)
    final_summary: Dict[str, dict] = {}

    for model in args.models:
        file_path = outputs_dir / f"{model}_analysis_output.jsonl"
        if not file_path.exists():
            print(f"[SKIP] Missing file: {file_path}")
            continue

        result = summarize_model_file(file_path)
        result["taxonomy_counts"] = ensure_prompt_taxonomy(result)
        final_summary[model] = result
        print_model_report(model, result)

    if args.save_json:
        save_path = Path(args.save_json)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(final_summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nSaved summary JSON to: {save_path}")


if __name__ == "__main__":
    main()
