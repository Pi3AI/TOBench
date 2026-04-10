#!/usr/bin/env python3
"""
Analyze failed-task logs, extract tool traces, and export JSONL records.
"""
import argparse
import json
import os
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple, Any

# Constants reused from extract_tool_trace.py logic.
LLM_REQ_MARKER = "--- [LLM Request] ---"
EVAL_STDOUT_MARKER = "== Evaluation STDOUT =="
EVAL_STDERR_MARKER = "== Evaluation STDERR =="
DEBUG_MODEL_CALL_PREFIX = "[DEBUG] ModelProvider: About to call chat.completions.create"
DEBUG_MODEL_RETURN_PREFIX = "[DEBUG] ModelProvider: chat.completions.create returned successfully"

ANSI_RE = re.compile(r"\x1B\[[0-?]*[ -/]*[@-~]")
FUNC_RE = re.compile(r"^\s*-\s*Function:\s*(.+?)\s*$")
ARGS_RE = re.compile(r"^\s*-\s*Arguments:\s*(.+?)\s*$")
FAILED_RE = re.compile(r"^\[[\d:]+\]\s*(.+?):\s*FAILED")


@dataclass
class ToolCall:
    function: str
    arguments: str
    result: str = ""
    is_error: bool = False


@dataclass
class Turn:
    index: int
    content: str
    tool_calls: List[ToolCall]


@dataclass
class EvalBlocks:
    stdout: str
    stderr: str


def normalize_text(text: str) -> str:
    text = ANSI_RE.sub("", text)
    lines = [ln.rstrip() for ln in text.splitlines()]
    return "\n".join(lines).strip("\n")


def trim_outer_blank_lines(lines: List[str]) -> List[str]:
    start = 0
    end = len(lines)
    while start < end and lines[start].strip() == "":
        start += 1
    while end > start and lines[end - 1].strip() == "":
        end -= 1
    return lines[start:end]


def find_first_line_index(lines: List[str], marker: str) -> Optional[int]:
    for i, line in enumerate(lines):
        if line.strip() == marker:
            return i
    return None


def split_turns(log_text: str) -> List[Turn]:
    lines = log_text.splitlines()
    marker_indices = [i for i, line in enumerate(lines) if line.strip() == LLM_REQ_MARKER]
    turns: List[Turn] = []

    for idx, start in enumerate(marker_indices):
        end = marker_indices[idx + 1] if idx + 1 < len(marker_indices) else len(lines)
        block = lines[start + 1 : end]

        debug_cut = None
        for j, ln in enumerate(block):
            if ln.startswith(DEBUG_MODEL_CALL_PREFIX):
                debug_cut = j
                break
        if debug_cut is not None:
            block = block[: debug_cut + 2] if debug_cut + 1 < len(block) and "returned successfully" in block[debug_cut + 1] else block[: debug_cut + 1]

        block = trim_outer_blank_lines(block)
        content = normalize_text("\n".join(block))
        tool_calls = parse_tool_calls(block)
        turns.append(Turn(index=idx + 1, content=content, tool_calls=tool_calls))

    return turns


def parse_tool_calls(lines: List[str]) -> List[ToolCall]:
    tool_calls: List[ToolCall] = []
    results: List[Tuple[str, bool]] = []

    i = 0
    while i < len(lines):
        line = lines[i]

        func_m = FUNC_RE.match(line)
        if func_m:
            fn = func_m.group(1).strip()
            args = ""
            if i + 1 < len(lines):
                arg_m = ARGS_RE.match(lines[i + 1])
                if arg_m:
                    args = arg_m.group(1).strip()
                    i += 1
            tool_calls.append(ToolCall(function=fn, arguments=args))
            i += 1
            continue

        if line.strip().startswith("🛠️ Tool -> Result:"):
            chunk: List[str] = []
            i += 1
            while i < len(lines):
                cur = lines[i]
                if cur.strip().startswith("🛠️ Tool -> Result:"):
                    break
                if FUNC_RE.match(cur):
                    break
                if cur.startswith(DEBUG_MODEL_CALL_PREFIX) or cur.startswith(DEBUG_MODEL_RETURN_PREFIX):
                    break
                chunk.append(cur)
                i += 1
            result_text = normalize_text("\n".join(trim_outer_blank_lines(chunk)))
            is_error = "error" in result_text.lower()
            results.append((result_text, is_error))
            continue

        i += 1

    for idx, tc in enumerate(tool_calls):
        if idx < len(results):
            tc.result = results[idx][0]
            tc.is_error = results[idx][1]

    return tool_calls


def extract_eval_blocks(log_text: str) -> EvalBlocks:
    lines = log_text.splitlines()

    stdout_idx = find_first_line_index(lines, EVAL_STDOUT_MARKER)
    stderr_idx = find_first_line_index(lines, EVAL_STDERR_MARKER)

    stdout = ""
    stderr = ""

    if stdout_idx is not None:
        stdout_end = stderr_idx if (stderr_idx is not None and stderr_idx > stdout_idx) else len(lines)
        stdout = normalize_text("\n".join(trim_outer_blank_lines(lines[stdout_idx + 1 : stdout_end])))

    if stderr_idx is not None:
        # Find the "Total Cost:" line and keep only content after it.
        stderr_lines = lines[stderr_idx + 1 :]
        total_cost_idx = None
        for i, ln in enumerate(stderr_lines):
            if ln.strip().startswith("Total Cost:"):
                total_cost_idx = i
                break
        if total_cost_idx is not None:
            stderr_lines = stderr_lines[total_cost_idx + 1 :]
        stderr = normalize_text("\n".join(trim_outer_blank_lines(stderr_lines)))

    return EvalBlocks(stdout=stdout, stderr=stderr)


def to_json_result(turns: List[Turn], eval_blocks: EvalBlocks) -> dict:
    trajectory: dict[str, Any] = {}

    for turn in turns:
        turn_key = f"turn{turn.index}"
        if turn.tool_calls:
            tc = turn.tool_calls[0]
            trajectory[turn_key] = {
                "tool_name": tc.function,
                "arguments": tc.arguments,
                "tool_result": tc.result,
                "is_error": "True" if tc.is_error else "False"
            }
        else:
            trajectory[turn_key] = {
                "tool_name": "",
                "arguments": "",
                "tool_result": turn.content,
                "is_error": "False"
            }

    result = {
        "trajectory": trajectory,
        "evaluation_logs": eval_blocks.stdout + "\n" + eval_blocks.stderr if eval_blocks.stdout or eval_blocks.stderr else ""
    }
    return result


def parse_failed_tasks(report_path: str) -> List[str]:
    """Parse failed task names from execution_report.txt."""
    failed_tasks = []
    with open(report_path, "r", encoding="utf-8") as f:
        for line in f:
            m = FAILED_RE.match(line.strip())
            if m:
                failed_tasks.append(m.group(1))
    return failed_tasks


def process_log_file(log_path: str) -> dict:
    """Process one log file and return trajectory plus evaluation logs."""
    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        log_text = f.read()

    turns = split_turns(log_text)
    eval_blocks = extract_eval_blocks(log_text)
    return to_json_result(turns, eval_blocks)


def main():
    parser = argparse.ArgumentParser(
        description="Extract failed-task trajectories from benchmark logs."
    )
    parser.add_argument(
        "--base_dir",
        default="/storage/liuzq/TOBench/outputs/qwen36",
        help="Model output root directory, e.g. /storage/liuzq/TOBench/outputs/qwen36",
    )
    parser.add_argument(
        "--output_path",
        default="/storage/liuzq/TOBench/outputs/qwen36_analysis.jsonl",
        help="Output JSONL path.",
    )
    args = parser.parse_args()

    base_dir = args.base_dir
    output_path = args.output_path

    # Two benchmark categories.
    folders = [
        "Customer_Service",
        "Intelligent_Creation",
    ]

    results = []

    for folder in folders:
        folder_path = os.path.join(base_dir, folder)
        report_path = os.path.join(folder_path, "execution_report.txt")

        if not os.path.exists(report_path):
            print(f"Warning: {report_path} not found, skipping...")
            continue

        # Parse failed tasks.
        failed_tasks = parse_failed_tasks(report_path)
        category = folder
        print(f"[{folder}] Found {len(failed_tasks)} failed tasks")

        for task_name in failed_tasks:
            # Locate the corresponding run.log for each failed task.
            task_dir = os.path.join(folder_path, task_name)
            log_path = os.path.join(task_dir, "run.log")

            if not os.path.exists(log_path):
                print(f"  Warning: {log_path} not found, skipping...")
                continue

            print(f"  Processing: {task_name}")
            try:
                result_data = process_log_file(log_path)
                result = {
                    "category": category,
                    "task": task_name,
                    "trajectory": result_data["trajectory"],
                    "evaluation_logs": result_data["evaluation_logs"]
                }
                results.append(result)
            except Exception as e:
                print(f"  Error processing {task_name}: {e}")

    # Write JSONL output.
    with open(output_path, "w", encoding="utf-8") as f:
        for result in results:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")

    print(f"\nDone. Wrote {len(results)} records to {output_path}")


if __name__ == "__main__":
    main()
