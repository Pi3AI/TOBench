"""
Evaluation Criteria Generator

This script extracts user and agent prompts from a task directory,
generates evaluation criteria using an LLM, and saves them as JSON.
"""

import json
import os
import argparse
from pathlib import Path
from openai import OpenAI
from prompt import EVAL_CRITERIA_SYSTEM_PROMPT
from configs.global_configs import global_configs


def extract_section(content, section_header, next_section_marker=None):
    """
    Extract a section from markdown content.

    Args:
        content: Full markdown content
        section_header: Header to start extraction from (e.g., "### User Persona")
        next_section_marker: Optional marker to stop at (e.g., "\n###")

    Returns:
        Extracted section content
    """
    if section_header not in content:
        return ""

    section_start = content.find(section_header)

    # Find the end of this section
    if next_section_marker:
        section_end = content.find(next_section_marker, section_start + 1)
    else:
        section_end = -1

    if section_end == -1:
        # No next section found, extract to end of file
        section_end = len(content)

    return content[section_start:section_end].strip()


def extract_case_content(task_path):
    """
    Extract user and agent prompts from task directory.

    Args:
        task_path: Path to the task directory containing docs folder

    Returns:
        Concatenated prompt string with user and agent settings
    """
    task_path = Path(task_path)
    docs_path = task_path / "docs"

    user_prompt_extracted = ""
    agent_prompt_extracted = ""

    # Extract user prompt from docs folder
    user_prompt_file = docs_path / "user_system_prompt.md"
    if user_prompt_file.exists():
        with open(user_prompt_file, 'r', encoding='utf-8') as f:
            user_content = f.read()

        # Extract User Persona section
        user_prompt_extracted += extract_section(
            user_content,
            "### User Persona",
            "\n###"
        ) + "\n\n"

        # Extract Instructions section
        user_prompt_extracted += extract_section(
            user_content,
            "### Instructions",
            "\n###"
        )

    # Extract agent prompt from docs folder
    agent_prompt_file = docs_path / "agent_system_prompt.md"
    if agent_prompt_file.exists():
        with open(agent_prompt_file, 'r', encoding='utf-8') as f:
            agent_content = f.read()

        # Extract Persona section
        agent_prompt_extracted += extract_section(
            agent_content,
            "### Persona",
            "\n###"
        ) + "\n\n"

        # Extract Domain Rules section (no next marker, go to end of file or next section)
        agent_prompt_extracted += extract_section(
            agent_content,
            "### Domain Rules",
            "\n##"
        )

    # Additional Note for this task
    addition_note = "检查`processed_QR.png`底部有没有白色文字'2026HorseSTARLIGHT'，而且文字不能遮挡二维码或者是超出图片边界；检查demo.png是否是16:9，然后图片中use code是否是'2026HorseSTARLIGHT',左上角有没有二维码，图片内容是否在和ground truth语义一致。"
    # Construct case prompt
    case_prompt = (
        "## Task Settings\n"
        "### User Settings\n" +
        user_prompt_extracted +
        "\n### Agent Settings\n" +
        agent_prompt_extracted +
        "\n### Additional Note\n" +
        addition_note 
    )

    return case_prompt


def generate_evaluation_criteria(case_prompt):
    """
    Generate evaluation criteria using LLM.

    Args:
        case_prompt: The concatenated prompt string

    Returns:
        Generated evaluation criteria as JSON object
    """
    client = OpenAI(
        api_key=global_configs["judge_llm_key"],
        base_url=global_configs["judge_llm_url"],
    )

    response = client.chat.completions.create(
        model=global_configs["judge_llm"],
        messages=[
            {
                "role": "system",
                "content": EVAL_CRITERIA_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": case_prompt
            }
        ],
        temperature=0.0,
    )

    content = response.choices[0].message.content.strip()
    
    # Strip markdown code blocks if present
    if content.startswith("```json"):
        content = content[7:]
    elif content.startswith("```"):
        content = content[3:]
    
    if content.endswith("```"):
        content = content[:-3]
        
    return content.strip()


def save_evaluation_criteria(criteria, task_path):
    """
    Save evaluation criteria to JSON file.

    Args:
        criteria: The evaluation criteria content
        task_path: Path to the task directory
    """
    task_path = Path(task_path)
    eval_dir = task_path / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)

    output_file = eval_dir / "evaluation_criteria.json"

    # Try to parse as JSON, if not, save as raw text
    try:
        criteria_json = json.loads(criteria)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(criteria_json, f, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        # If not JSON, save as raw text
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(criteria)

    print(f"Evaluation criteria saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate evaluation criteria for a task"
    )
    parser.add_argument(
        "--task_path",
        required=True,
        help="Path to the task directory"
    )

    args = parser.parse_args()

    # Extract case content
    print(f"Extracting content from: {args.task_path}")
    case_content = extract_case_content(args.task_path)
    print(f"Extracted case content:\n{case_content}\n")

    # Generate evaluation criteria
    print("Generating evaluation criteria...")
    criteria = generate_evaluation_criteria(case_content)
    print(f"Generated criteria:\n{criteria}\n")

    # Save evaluation criteria
    save_evaluation_criteria(criteria, args.task_path)

    print("Done!")


if __name__ == "__main__":
    main()