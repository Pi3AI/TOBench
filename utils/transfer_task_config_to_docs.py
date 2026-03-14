#!/usr/bin/env python3
"""
Sync portions of task_config.json into the corresponding docs/* prompts.

Usage:
    python utils/transfer_task_config_to_docs.py \
        --task-path tasks/Custom_Service_LIU/Ecommence-Influncer_Review

The script will read task_config.json under the provided directory and
overwrite sections inside docs/agent_system_prompt.md and
docs/user_system_prompt.md with rewritten content derived from agent_config,
user_request, and turn_mode.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from textwrap import dedent


SECTION_PATTERN = re.compile(r"(#{1,6}\s+.+)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rewrite docs/* prompts based on task_config.json content."
    )
    parser.add_argument(
        "--task-path",
        required=True,
        help="Path to the task directory containing task_config.json and docs/",
    )
    return parser.parse_args()


def load_task_config(task_dir: Path) -> dict:
    config_path = task_dir / "task_config.json"
    if not config_path.exists():
        raise FileNotFoundError(f"Missing task_config.json under {task_dir}")
    with config_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def rewrite_persona(role: str) -> str:
    if not role:
        return "Serve as the designated persona and ensure all deliverables meet campaign standards."
    return (
        f"Act as a seasoned {role} who safeguards digital deliverables, ensuring every "
        "asset adheres to the campaign's publishing standards."
    )


def rewrite_domain_rules(rules: str) -> str:
    if not rules:
        return "Follow the latest domain rules provided by the marketing operations team."
    return rules.strip()


def rewrite_user_persona(user_intro: str) -> str:
    if not user_intro:
        return "The requester has not provided a persona. Ask for clarification if needed."
    return user_intro.strip()


def rewrite_instructions(instruction: str) -> str:
    if not instruction:
        return "Instructions were not supplied in the task configuration."
    return instruction.strip()


def replace_section(markdown: str, heading: str, new_body: str) -> str:
    """
    Replace the block immediately following `heading` (e.g., '### Persona')
    up to the next markdown heading of any level.
    """
    lines = markdown.splitlines()
    target = heading.strip()

    try:
        start_idx = next(
            i for i, line in enumerate(lines) if line.strip() == target
        )
    except StopIteration as exc:
        raise ValueError(f"Heading '{heading}' not found in document.")

    end_idx = len(lines)
    for i in range(start_idx + 1, len(lines)):
        stripped = lines[i].lstrip()
        if stripped.startswith("#"):
            end_idx = i
            break

    new_block_lines = [heading, new_body.strip(), ""]
    new_lines = lines[:start_idx] + new_block_lines + lines[end_idx:]
    return "\n".join(new_lines)


def update_agent_doc(task_dir: Path, agent_config: dict) -> None:
    agent_doc = task_dir / "docs" / "agent_system_prompt.md"
    if not agent_doc.exists():
        raise FileNotFoundError(f"agent_system_prompt.md missing under {task_dir}/docs")

    content = agent_doc.read_text(encoding="utf-8")
    persona_text = rewrite_persona(agent_config.get("role", ""))
    domain_rules_text = rewrite_domain_rules(agent_config.get("domain_rules", ""))

    content = replace_section(content, "### Persona", persona_text)
    content = replace_section(content, "### Domain Rules", domain_rules_text)

    agent_doc.write_text(content, encoding="utf-8")


def update_user_doc(task_dir: Path, user_request: dict, turn_mode: str) -> None:
    user_doc = task_dir / "docs" / "user_system_prompt.md"
    if not user_doc.exists():
        raise FileNotFoundError(f"user_system_prompt.md missing under {task_dir}/docs")

    content = user_doc.read_text(encoding="utf-8")
    persona_text = rewrite_user_persona(user_request.get("user_intro", ""))
    instruction_text = rewrite_instructions(user_request.get("instruction", ""))
    turn_mode_text = (turn_mode or "single_turn").strip()

    content = replace_section(content, "### User Persona", persona_text)
    content = replace_section(content, "### Instructions", instruction_text)
    content = replace_section(content, "### Turn Mode", turn_mode_text)

    user_doc.write_text(content, encoding="utf-8")


def main() -> None:
    args = parse_args()
    task_dir = Path(args.task_path).resolve()
    config = load_task_config(task_dir)

    meta = config.get("meta", {})
    agent_config = meta.get("agent_config", {})
    user_request = meta.get("user_request", {})
    turn_mode = meta.get("turn_mode", "single_turn")

    update_agent_doc(task_dir, agent_config)
    update_user_doc(task_dir, user_request, turn_mode)

    print(
        dedent(
            f"""
            Updated documentation for task: {task_dir}
              - Persona & Domain Rules refreshed from agent_config
              - User Persona, Instructions, and Turn Mode refreshed from user_request/meta
            """
        ).strip()
    )


if __name__ == "__main__":
    main()
