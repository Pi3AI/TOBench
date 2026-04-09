#!/usr/bin/env python3
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from openai import OpenAI
from collect_info.distill import prompt
from collect_info.distill.prompt import TASK_PROMPT, TRAJECTORY_PROMPT, DOMAIN_PROMPT
from dotenv import load_dotenv
load_dotenv()

class DistillPipeline:
    def __init__(self,
    mcp_detail_path, 
    required_servers,
    model: str = "gemini-2.5-pro", 
    temperature: float = 1.0, ):
        self.mcp_detail_path = mcp_detail_path
        self.client = OpenAI(
            api_key=os.getenv("GEMINI2_5_PRO_API_KEY"),
            base_url=os.getenv("GEMINI2_5_PRO_URL")
        )
        # print("API check", os.getenv("GEMINI2_5_PRO_API_KEY"), os.getenv("GEMINI2_5_PRO_URL"))
        self.model = model
        self.temperature = temperature

    # recommend mcp servers
    @staticmethod
    def extract_required_params(input_schema: dict) -> list:
        """Extract required parameter names from input_schema."""
        return input_schema.get("required", [])
    
    def extract_mcp_brief(self, mcp_detail_path, output_path) -> list:
        """
        """                
        results = []
        with open(mcp_detail_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                data = json.loads(line)
                brief = {
                        "server_name": data.get("server_name", ""),
                        "tools": []
                    }
                
                for tool in data.get("tools", []):
                    tool_brief = {
                        "name": tool.get("name", ""),
                        "input_schema": self.extract_required_params(tool.get("input_schema", {}))
                    }
                    brief["tools"].append(tool_brief)
                
                results.append(brief)
        
        with open(output_path, "w", encoding="utf-8") as f:
            for item in results:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        
        print(f"[MCP Brief] Extracted {len(results)} services -> {output_path}")
        return results
    
    def extract_mcp_full(self, mcp_detail_path, required_servers: list = []) -> list:
        """
        Extract full MCP information from mcp_details_summary.jsonl.
        """
        results = []
        with open(mcp_detail_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                if not required_servers or data.get("server_name", "") in required_servers:
                    results.append(data)
        
        print(f"[MCP Full] Extracted {len(results)} services")
        return results
    
    # domain specific actions
    # need more special design
    def load_domain_actions(self, domain_actions_json) -> dict:
        with open(domain_actions_json, 'r', encoding='utf-8') as f:
            return json.load(f)

    # prompt
    def _parse_json_response(self, text: str) -> Optional[dict]:
        match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError as e:
                print(f"[Parse] Failed to parse JSON: {e}")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            print("[Parse] Unable to parse response as JSON")
            print(f"[Parse] Raw response:\n{text[:500]}...")
        return None
    
    def generate_domains(self, category, subcategory, mcp_detail_path, max_retries=3):
        mcp_details = []
        with open(mcp_detail_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    mcp_details.append(json.loads(line))
        
        mcp_detail_str = json.dumps(mcp_details, ensure_ascii=False, indent=2)

        prompt = DOMAIN_PROMPT.format(
            category=category,
            subcategory=subcategory,
            mcp=mcp_detail_str
        )

        for attempt in range(max_retries):
            try:
                print(f"  - Attempt {attempt + 1}/{max_retries}...")
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature
                )
                text = resp.choices[0].message.content
                result = self._parse_json_response(text)
                if result and isinstance(result, list) and len(result) == 10:
                    return result
                else:
                    count = len(result) if isinstance(result, list) else "N/A"
                    print(f"  [Warning] Invalid result count (Expected 10, got {count}) or format (Attempt {attempt + 1})")
            except Exception as e:
                print(f"  [Error] API Error (Attempt {attempt + 1}): {e}")
            
        return None

    def generate_tasks(self, domain: dict, difficulty: str, max_retries=3):
        """
        Generate a single task for the given domain and difficulty level.
        Args:
            domain: Domain dict with name, description, candidate_mcp
            difficulty: "easy" | "medium" | "hard"
        Returns:
            A single task dict, or None if failed
        """
        required_servers = domain.get("candidate_mcp", [])
        mcps = self.extract_mcp_full(self.mcp_detail_path, required_servers)
        mcp_str = json.dumps(mcps, ensure_ascii=False, indent=2)
        domain_str = json.dumps(domain, ensure_ascii=False, indent=2)
        
        prompt = TASK_PROMPT.format(
            domain=domain_str,
            mcp=mcp_str,
            difficulty=difficulty
        )

        for attempt in range(max_retries):
            try:
                print(f"  - Attempt {attempt + 1}/{max_retries} (difficulty={difficulty})...")
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=self.temperature
                )
                text = resp.choices[0].message.content
                result = self._parse_json_response(text)
                
                # Now expecting a single dict, not a list
                if result and isinstance(result, dict):
                    if "user_request" in result and "agent_config" in result:
                        return result
                    else:
                        print(f"  [Warning] Missing user_request/agent_config (Attempt {attempt + 1})")
                else:
                    print(f"  [Warning] Expected dict, got {type(result).__name__} (Attempt {attempt + 1})")
            except Exception as e:
                print(f"  [Error] API Error (Attempt {attempt + 1}): {e}")
            
        return None

    def generate_trajectories(self, task: dict, required_servers: list, max_retries=3):
        """
        Generate trajectory for a single task.
        Returns a trajectory object for the task.
        """
        mcps = self.extract_mcp_full(self.mcp_detail_path, required_servers)
        mcps_str = json.dumps(mcps, ensure_ascii=False, indent=2)
        task_str = json.dumps(task, ensure_ascii=False, indent=2)
        
        # Generate trajectory for single task
        prompt = TRAJECTORY_PROMPT.format(
            task_str=task_str,
            mcps_str=mcps_str
        )

        for attempt in range(max_retries):
            try:
                print(f"    - Trajectory generation attempt {attempt + 1}/{max_retries}...")
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature
                )
                text = resp.choices[0].message.content
                result = self._parse_json_response(text)
                
                # Validate result is a dict with required fields
                if result and isinstance(result, dict) and "conversations" in result:
                    return result
                else:
                    print(f"    [Warning] Invalid trajectory format (Attempt {attempt + 1})")
            except Exception as e:
                print(f"    [Error] API Error (Attempt {attempt + 1}): {e}")
            
        return None

if __name__ == "__main__":
    mcp_detail = "./pipeline/distill/config/mcp_details_summary.json"
    mcp_brief = "./pipeline/distill/config/mcp_brief.json"
    category_config_path = "./pipeline/distill/config/category.json"
    
    # Pipeline
    pipeline = DistillPipeline(
        mcp_detail_path=mcp_detail,
        required_servers=[],
    )
    
    # Load category config
    with open(category_config_path, "r", encoding="utf-8") as f:
        category_config = json.load(f)
    
    # Make mcp_brief.json
    pipeline.extract_mcp_brief(mcp_detail_path=mcp_detail, output_path=mcp_brief)
    

    # # --- Start Domain Generation ---
    domain_output_path = "./pipeline/distill/config/domain.json"
    
    # Load existing domain results if available
    domain_results = []
    if os.path.exists(domain_output_path):
        try:
            with open(domain_output_path, "r", encoding="utf-8") as f:
                domain_results = json.load(f)
            print(f"Loaded {len(domain_results)} existing domain entries.")
        except json.JSONDecodeError:
            print("Existing domain.json is invalid, starting fresh.")
            domain_results = []
    
    # Create a map for quick lookup
    existing_domains_map = {
        (item["category"], item["subcategory"]): item 
        for item in domain_results
    }
    
    print(f"Processing {len(category_config)} categories...")

    # Loop through all categories
    for i, entry in enumerate(category_config):
        # if i > 0 :
        #     break
        category = entry["category"]
        subcategory = entry["subcategory"]
        
        # Check if already generated and has domains
        key = (category, subcategory)
        if key in existing_domains_map and existing_domains_map[key].get("domains"):
            print(f"[{i+1}/{len(category_config)}] Skipping {category}/{subcategory} (Already done)")
            continue

        # Generate Domains
        print(f"\n[{i+1}/{len(category_config)}] Generating Domains for {category} / {subcategory} ===")
        domains = pipeline.generate_domains(
            category=category,
            subcategory=subcategory,
            mcp_detail_path=mcp_detail
        )
        
        # Prepare entry for domain.json
        result_entry = {
            "category": category,
            "subcategory": subcategory,
            "domains": domains if domains else []
        }
        
        # Update or append
        if key in existing_domains_map:
            # Update existing entry in list (need to find index)
            for idx, item in enumerate(domain_results):
                if item["category"] == category and item["subcategory"] == subcategory:
                    domain_results[idx] = result_entry
                    break
            existing_domains_map[key] = result_entry
        else:
            domain_results.append(result_entry)
            existing_domains_map[key] = result_entry
        
        if domains:
            print(f"Generated {len(domains)} domains")
            # Incremental save
            with open(domain_output_path, "w", encoding="utf-8") as f:
                json.dump(domain_results, f, ensure_ascii=False, indent=4)
        else:
            print("[Error] Failed to generate domains")

    # Final Write (just in case)
    with open(domain_output_path, "w", encoding="utf-8") as f:
        json.dump(domain_results, f, ensure_ascii=False, indent=4)
    print(f"\n[Done] All domains written to {domain_output_path}")



    # --- Start Task Generation ---
    print("\n=== Starting Task Generation ===")
    
    domain_output_path = "./pipeline/distill/config/domain.json"
    DIFFICULTY_LEVELS = ["easy", "medium", "hard"]
    
    # Reload domain results to be sure we have the latest
    with open(domain_output_path, "r", encoding="utf-8") as f:
        domain_results = json.load(f)

    for i, entry in enumerate(domain_results):
        # if i > 0:
        #     break
        category = entry["category"]
        subcategory = entry["subcategory"]
        domains = entry.get("domains", [])
        
        print(f"\n[{i+1}/{len(domain_results)}] Processing {category} / {subcategory} ({len(domains)} domains)...")
        
        # Prepare output directory
        output_dir = Path(f"./pipeline/distill/outputs/{category}/{subcategory}")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for j, domain in enumerate(domains):
            domain_name = domain.get("name", f"domain_{j}")
            # Sanitize filename
            safe_name = "".join(c for c in domain_name if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_')
            output_file = output_dir / f"{safe_name}.json"
            
            # Load existing data or create new
            if output_file.exists():
                with open(output_file, "r", encoding="utf-8") as f:
                    output_data = json.load(f)
                existing_tasks = output_data.get("tasks", [])
                existing_difficulties = {t.get("task_difficulty") for t in existing_tasks}
            else:
                output_data = {
                    "category": category,
                    "subcategory": subcategory,
                    "domain": domain,
                    "tasks": []
                }
                existing_difficulties = set()
            
            # Generate task for each missing difficulty
            for difficulty in DIFFICULTY_LEVELS:
                if difficulty in existing_difficulties:
                    print(f"  - Skipping {domain_name} ({difficulty}) - already exists")
                    continue
                
                print(f"  - Generating {difficulty} task for: {domain_name}")
                task = pipeline.generate_tasks(domain=domain, difficulty=difficulty)
                
                if task:
                    output_data["tasks"].append(task)
                    # Incremental save after each task
                    with open(output_file, "w", encoding="utf-8") as f:
                        json.dump(output_data, f, ensure_ascii=False, indent=4)
                    print(f"    -> Saved {difficulty} task to {output_file}")
                else:
                    print(f"    -> [Error] Failed to generate {difficulty} task")

    print("\n[Done] Task generation complete.")



    # --- Start Trajectory Generation ---
    # print("\n=== Starting Trajectory Generation ===")

    # domain_output_path = "./pipeline/distill/config/domain.json"

    # # Load domain.json to find all domains
    # with open(domain_output_path, "r", encoding="utf-8") as f:
    #     domain_results = json.load(f)
    
    # for i, entry in enumerate(domain_results):
    #     if i > 0:
    #         break
    #     category = entry["category"]
    #     subcategory = entry["subcategory"]
    #     domains = entry.get("domains", [])
        
    #     print(f"\n[{i+1}/{len(domain_results)}] Processing {category} / {subcategory} ({len(domains)} domains)...")
        
    #     # Output directory for this category/subcategory
    #     output_dir = Path(f"collect_info/distill/outputs/{category}/{subcategory}")
        
    #     if not output_dir.exists():
    #         print(f"  - Output directory does not exist, skipping...")
    #         continue
        
    #     for j, domain in enumerate(domains):
    #         domain_name = domain.get("name", f"domain_{j}")
    #         # Sanitize filename (same logic as task generation)
    #         safe_name = "".join(c for c in domain_name if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_')
    #         output_file = output_dir / f"{safe_name}.json"
            
    #         if not output_file.exists():
    #             print(f"  - Skipping {domain_name} (Task file does not exist)")
    #             continue
            
    #         # Load existing task data
    #         with open(output_file, "r", encoding="utf-8") as f:
    #             task_data = json.load(f)
            
    #         tasks = task_data.get("tasks", [])
    #         if not tasks:
    #             print(f"  - Skipping {domain_name} (No tasks)")
    #             continue
            
    #         # Filter tasks that need trajectory generation
    #         tasks_needing_trajectory = []
    #         task_indices = []
    #         for idx, task in enumerate(tasks):
    #             # Check if trajectory already exists (has 'conversations' key)
    #             if "conversations" not in task:
    #                 tasks_needing_trajectory.append(task)
    #                 task_indices.append(idx)
            
    #         if not tasks_needing_trajectory:
    #             print(f"  - Skipping {domain_name} (All tasks already have trajectories)")
    #             continue
            
    #         print(f"  - Generating trajectories for: {domain_name} ({len(tasks_needing_trajectory)} tasks need trajectories)")
            
    #         # Process each task individually
    #         all_success = True
    #         for task_num, (task_idx, task) in enumerate(zip(task_indices, tasks_needing_trajectory), 1):
    #             difficulty = task.get("task_difficulty", "unknown")
    #             task_name = task.get("task_name", f"task_{task_idx}")
    #             print(f"    - Task {task_num}/{len(tasks_needing_trajectory)}: {task_name} ({difficulty})")
                
    #             # Collect required MCP servers for this task
    #             required_servers = task.get("required_mcp", [])
                
    #             # Generate trajectory for single task
    #             trajectory = pipeline.generate_trajectories(
    #                 task=task,
    #                 required_servers=required_servers
    #             )
                
    #             if trajectory:
    #                 # Merge trajectory into task
    #                 tasks[task_idx]["conversations"] = trajectory.get("conversations", [])
    #                 tasks[task_idx]["expected_outputs"] = trajectory.get("expected_outputs", [])
    #                 tasks[task_idx]["evaluation"] = trajectory.get("evaluation", {})
    #                 tasks[task_idx]["meta_data"] = trajectory.get("meta_data", {})
                    
    #                 # Incremental save after each task
    #                 task_data["tasks"] = tasks
    #                 with open(output_file, "w", encoding="utf-8") as f:
    #                     json.dump(task_data, f, ensure_ascii=False, indent=4)
    #                 print(f"      -> Task {task_num} saved")
    #             else:
    #                 print(f"      -> [Error] Task {task_num} failed")
    #                 all_success = False
            
    #         if all_success:
    #             print(f"    -> All tasks completed for {domain_name}")
    #         else:
    #             print(f"    -> Some tasks failed for {domain_name}")

    # print("\n[Done] Trajectory generation complete.")
    

