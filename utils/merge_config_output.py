"""
Utility script to copy supporting configuration assets (docs/, evaluation/, and
.task_config.json) from tasks/Intelligent_Creation into the corresponding
outputs/Intelligent_Creation task folders.
"""

from __future__ import annotations

import argparse
import os
import shutil
from typing import Dict, List, Tuple


Asset = Tuple[str, bool]  # (name, is_directory)


def _copy_directory(src: str, dst: str, overwrite: bool) -> str:
    if not os.path.isdir(src):
        return "missing_source"

    if os.path.exists(dst):
        if not overwrite:
            return "exists"
        shutil.rmtree(dst)

    shutil.copytree(src, dst)
    return "copied"


def _copy_file(src: str, dst: str, overwrite: bool) -> str:
    if not os.path.isfile(src):
        return "missing_source"

    if os.path.exists(dst) and not overwrite:
        return "exists"

    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return "copied"


def merge_intelligent_creation_configs(
    tasks_root: str | None = None,
    outputs_root: str | None = None,
    overwrite: bool = False,
    verbose: bool = True,
) -> Dict[str, Dict[str, str]]:
    """
    Copy docs/, evaluation/, and .task_config.json for each task present in
    outputs/Intelligent_Creation from the matching task under
    tasks/Intelligent_Creation.

    Returns a nested dict keyed by task name describing the outcome for each
    asset: {"copied", "exists", "missing_source"}.
    """

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    tasks_root = tasks_root or os.path.join(repo_root, "tasks", "Intelligent_Creation")
    outputs_root = outputs_root or os.path.join(
        repo_root, "outputs", "Intelligent_Creation"
    )

    if not os.path.isdir(tasks_root):
        raise FileNotFoundError(f"tasks_root not found: {tasks_root}")
    if not os.path.isdir(outputs_root):
        raise FileNotFoundError(f"outputs_root not found: {outputs_root}")

    assets: List[Asset] = [
        ("docs", True),
        ("evaluation", True),
        (".task_config.json", False),
    ]

    summary: Dict[str, Dict[str, str]] = {}
    for task_name in sorted(os.listdir(outputs_root)):
        output_task_dir = os.path.join(outputs_root, task_name)
        if not os.path.isdir(output_task_dir):
            continue

        source_task_dir = os.path.join(tasks_root, task_name)
        task_summary: Dict[str, str] = {}
        if not os.path.isdir(source_task_dir):
            task_summary["task"] = "missing_source"
            summary[task_name] = task_summary
            if verbose:
                print(f"[WARN] Source task missing, skipped: {task_name}")
            continue

        for asset_name, is_dir in assets:
            src_path = os.path.join(source_task_dir, asset_name)
            dst_path = os.path.join(output_task_dir, asset_name)
            if is_dir:
                result = _copy_directory(src_path, dst_path, overwrite)
            else:
                result = _copy_file(src_path, dst_path, overwrite)
            task_summary[asset_name] = result

        summary[task_name] = task_summary
        if verbose:
            copied = [k for k, v in task_summary.items() if v == "copied"]
            if copied:
                print(f"[OK] {task_name}: copied {', '.join(copied)}")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Copy docs/, evaluation/, and .task_config.json from task definitions "
        "into output task folders for Intelligent_Creation."
    )
    parser.add_argument(
        "--tasks-root",
        type=str,
        default=None,
        help="Override path to tasks/Intelligent_Creation directory.",
    )
    parser.add_argument(
        "--outputs-root",
        type=str,
        default=None,
        help="Override path to outputs/Intelligent_Creation directory.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite assets when destination already exists.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress per-task logs.",
    )

    args = parser.parse_args()
    merge_intelligent_creation_configs(
        tasks_root=args.tasks_root,
        outputs_root=args.outputs_root,
        overwrite=args.overwrite,
        verbose=not args.quiet,
    )


if __name__ == "__main__":
    main()
