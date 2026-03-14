import os
import re
from pathlib import Path

def analyze_tasks(base_dir):
    """
    Analyzes tasks in the given base directory and extracts their 'Pass' status from run.log.
    """
    base_path = Path(base_dir)
    if not base_path.is_dir():
        print(f"Error: {base_dir} is not a directory.")
        return

    results = []
    # Iterate through each task folder in the base directory
    for task_folder in sorted(base_path.iterdir()):
        if not task_folder.is_dir():
            continue
        
        task_name = task_folder.name
        # Skip specific non-task directories and files
        if task_name in ["judge.py", "judge.txt", "status", "logs", "workspaces"]:
            continue
        
        run_log_path = task_folder / "run.log"
        eval_res_path = task_folder / "eval_res.json"
        status_json_path = task_folder / "status.json"
        
        status = "none"
        
        # Priority 1: Check eval_res.json for explicit pass status
        if eval_res_path.exists():
            try:
                import json
                with open(eval_res_path, 'r', encoding='utf-8') as f:
                    eval_data = json.load(f)
                    pass_val = eval_data.get('pass')
                    if pass_val is True:
                        status = "True"
                    elif pass_val is False:
                        status = "False"
                    elif pass_val is None:
                        status = "None"
            except Exception:
                pass

        # Priority 2: If status still none, check run.log
        if status == "none" and run_log_path.exists():
            try:
                with open(run_log_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    matches = re.findall(r"Pass:\s*(True|False|None)", content)
                    if matches:
                        status = matches[-1]
            except Exception:
                pass
        
        # Priority 3: Check status.json for failure/running status if still none
        if status == "none" and status_json_path.exists():
            try:
                import json
                with open(status_json_path, 'r', encoding='utf-8') as f:
                    status_data = json.load(f)
                    if status_data.get('running') == 'failed' or status_data.get('evaluation') is False:
                        status = "False"
            except Exception:
                pass

        results.append(f"{task_name}: {status}")

    # Write to judge.txt in the base directory
    output_file ="./judge.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(results))
    
    print(f"Analysis complete. Results written to {output_file}")

if __name__ == "__main__":
    # target_dir = "/storage/liuzq/TOBench/outputs/gemini31pro/Customer_Service_LIU"
    target_dir = "/storage/liuzq/TOBench/outputs/gemini31pro/Intelligent_Creation_LIU"
    analyze_tasks(target_dir)
