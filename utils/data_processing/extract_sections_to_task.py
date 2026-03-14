#!/usr/bin/env python3
"""
Extract ### User Persona and ### Instructions from user_system_prompt.md
and write them to task.md with a blank line between them.

Usage:
    python extract_sections_to_task.py <base_path>

Example:
    python extract_sections_to_task.py /storage/liuzq/TOBench/tasks/Intelligent_Creation_LIU
"""

import argparse
import os
from pathlib import Path


def extract_section_content(lines, section_header):
    """
    Extract content after a section header until the next section header or end of file.
    """
    section_start = None
    for i, line in enumerate(lines):
        if line.strip() == section_header:
            section_start = i + 1
            break
    
    if section_start is None:
        return None
    
    # Find the end of this section (next ### heading or end of file)
    section_content = []
    for i in range(section_start, len(lines)):
        line = lines[i]
        if line.strip().startswith("### ") and line.strip() != section_header:
            break
        section_content.append(line)
    
    # Remove trailing empty lines
    while section_content and section_content[-1].strip() == "":
        section_content.pop()
    
    return "\n".join(section_content).strip()


def process_task(task_path):
    """
    Process a single task directory.
    """
    user_prompt_path = task_path / "docs" / "user_system_prompt.md"
    task_md_path = task_path / "docs" / "task.md"
    
    if not user_prompt_path.exists():
        print(f"Skipping {task_path.name}: user_system_prompt.md not found")
        return
    
    # Read user_system_prompt.md
    with open(user_prompt_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    # Extract sections
    user_persona = extract_section_content(lines, "### User Persona")
    instructions = extract_section_content(lines, "### Instructions")
    
    if user_persona is None or instructions is None:
        print(f"Skipping {task_path.name}: Required sections not found")
        return
    
    # Write to task.md
    content = f"{user_persona}\n\n{instructions}"
    
    with open(task_md_path, "w", encoding="utf-8") as f:
        f.write(content)
    
    print(f"Processed {task_path.name}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract ### User Persona and ### Instructions from user_system_prompt.md "
                    "and write them to task.md with a blank line between them."
    )
    parser.add_argument(
        "base_path",
        type=str,
        help="Base path to the tasks directory (e.g., /storage/liuzq/TOBench/tasks/Intelligent_Creation_LIU)"
    )
    args = parser.parse_args()
    
    base_path = Path(args.base_path)
    
    if not base_path.exists():
        print(f"Base path not found: {base_path}")
        return
    
    # Process all task directories
    for task_dir in base_path.iterdir():
        if task_dir.is_dir():
            process_task(task_dir)
    
    print("Done!")


if __name__ == "__main__":
    main()
