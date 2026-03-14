#!/usr/bin/env python3
"""
批量替换所有任务中的 Conversation Termination Rules
"""
import os
import re
from pathlib import Path

# 新的终止规则内容
NEW_TERMINATION_RULES = """### Conversation Termination Rules
- First message: clearly state your task request only. Do not end the conversation or send the termination command in this message.
- Then wait for the intelligent agent to complete all tasks and present or explain the results to you.
- Only when you confirm that the agent has completed all tasks, or the agent explicitly states that the task is finished, send the termination command `#### STOP` in a separate message."""

def replace_termination_rules(file_path: Path) -> bool:
    """
    替换或添加文件中的终止规则
    
    Args:
        file_path: 文件路径
    
    Returns:
        True 如果文件被修改，False 如果文件未被修改或出错
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式匹配并替换 Conversation Termination Rules 部分
        # 匹配从 "### Conversation Termination Rules" 开始到下一个 ## 或文件结尾
        pattern = r'### Conversation Termination Rules.*?(?=\n##|$)'
        
        if re.search(pattern, content, re.DOTALL):
            # 如果存在，替换它
            new_content = re.sub(pattern, NEW_TERMINATION_RULES, content, count=1, flags=re.DOTALL)
            
            if new_content != content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                return True
        else:
            # 如果不存在，在文件末尾添加
            # 确保文件以换行符结尾
            if not content.endswith('\n'):
                content += '\n'
            
            new_content = content + '\n' + NEW_TERMINATION_RULES
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            return True
        
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def main():
    """主函数"""
    # 查找所有 user_system_prompt.md 文件
    tasks_dir = Path("/root/projects/TOBench/tasks")
    
    if not tasks_dir.exists():
        print(f"Tasks directory not found: {tasks_dir}")
        return
    
    # 查找所有 user_system_prompt.md 文件
    prompt_files = list(tasks_dir.rglob("user_system_prompt.md"))
    
    if not prompt_files:
        print("No user_system_prompt.md files found")
        return
    
    print(f"Found {len(prompt_files)} user_system_prompt.md files")
    
    # 统计
    modified_count = 0
    skipped_count = 0
    
    for file_path in prompt_files:
        if replace_termination_rules(file_path):
            print(f"✓ Modified: {file_path}")
            modified_count += 1
        else:
            print(f"- Skipped: {file_path}")
            skipped_count += 1
    
    print(f"\nSummary:")
    print(f"  Modified: {modified_count}")
    print(f"  Skipped: {skipped_count}")
    print(f"  Total: {len(prompt_files)}")

if __name__ == "__main__":
    main()
