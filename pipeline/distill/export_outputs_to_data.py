#!/usr/bin/env python3
import argparse
import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict


def _safe_dir_name(name: str) -> str:
    # Keep behavior aligned with distill/main.py output naming
    return "".join(c for c in name if c.isalnum() or c in (" ", "-", "_", ".")).strip().replace(" ", "_")


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def export_outputs_to_data(src_outputs_dir: Path, dst_data_dir: Path, overwrite: bool) -> None:
    if not src_outputs_dir.exists():
        raise FileNotFoundError(f"Source outputs directory not found: {src_outputs_dir}")

    json_files = sorted(src_outputs_dir.rglob("*.json"))
    for src_file in json_files:
        # Expect: outputs/<category>/<subcategory>/<domain>.json
        rel = src_file.relative_to(src_outputs_dir)
        if len(rel.parts) != 3:
            continue

        category, subcategory, domain_file = rel.parts
        domain_stem = Path(domain_file).stem

        # Target:
        # data/<category>/<subcategory>/<domain_stem>/<domain_file>
        # and create task1/task2/task3 subfolders under <domain_stem>/
        dst_domain_dir = dst_data_dir / category / subcategory / domain_stem
        dst_domain_dir.mkdir(parents=True, exist_ok=True)

        dst_json_path = dst_domain_dir / domain_file
        if dst_json_path.exists() and not overwrite:
            # Still ensure task folders exist
            for i in range(1, 4):
                (dst_domain_dir / f"task{i}").mkdir(parents=True, exist_ok=True)
            continue

        shutil.copyfile(src_file, dst_json_path)

        for i in range(1, 4):
            (dst_domain_dir / f"task{i}").mkdir(parents=True, exist_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Mirror distill outputs into data/ with one folder per task.")
    parser.add_argument(
        "--src",
        default="collect_info/distill/outputs",
        help="Source outputs directory (default: collect_info/distill/outputs)",
    )
    parser.add_argument(
        "--dst",
        default="collect_info/data",
        help="Target data directory (default: collect_info/data)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing task.json files.",
    )
    args = parser.parse_args()

    export_outputs_to_data(Path(args.src), Path(args.dst), overwrite=args.overwrite)


if __name__ == "__main__":
    main()
