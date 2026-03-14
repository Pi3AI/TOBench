#!/usr/bin/env python3
"""
Copy docs, evaluation, and groundtruth_workspace from tasks to outputs.
Only copies if both source and destination task directories exist.
"""

import os
import shutil
from pathlib import Path

TASKS_ROOT = Path("./tasks/Customer_Service_LIU")
OUTPUTS_ROOT = Path("./outputs/Customer_Service_LIU")

# Directories to copy
DIRS_TO_COPY = ["docs", "evaluation", "groundtruth_workspace"]


def copy_task_dirs():
    """Copy specified directories from tasks to outputs for matching tasks."""
    
    # Get all task directories in tasks
    task_dirs = [d for d in TASKS_ROOT.iterdir() if d.is_dir()]
    
    copied_count = 0
    skipped_count = 0
    
    for task_dir in task_dirs:
        task_name = task_dir.name
        output_task_dir = OUTPUTS_ROOT / task_name
        
        # Check if output directory exists
        if not output_task_dir.exists():
            print(f"Skipping {task_name}: Output directory does not exist")
            skipped_count += 1
            continue
        
        # Copy each specified directory
        for dir_name in DIRS_TO_COPY:
            src_dir = task_dir / dir_name
            dst_dir = output_task_dir / dir_name
            
            if not src_dir.exists():
                print(f"  Skipping {dir_name}: Source does not exist")
                continue
            
            # Remove destination if it already exists
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            
            # Copy directory
            shutil.copytree(src_dir, dst_dir)
            print(f"  Copied {dir_name}/")
        
        copied_count += 1
        print(f"✓ Copied files for {task_name}")
    
    print(f"\nSummary:")
    print(f"  Copied: {copied_count} tasks")
    print(f"  Skipped: {skipped_count} tasks")


if __name__ == "__main__":
    copy_task_dirs()
