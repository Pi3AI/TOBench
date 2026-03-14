#!/usr/bin/env python3
"""
Analyze task statistics from the TOBench tasks directory.

This script collects statistics about:
1. Task categories and subcategories (domains)
2. Task count per domain and percentage of total
3. Difficulty distribution (easy, medium, hard)
4. Tool usage statistics (min, max, average tools per task)
"""

import json
import re
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Tuple


# Category and Subcategory mapping based on user specification
CATEGORY_SUBCATEGORY_MAP = {
    'Customer_Service': [
        'Automotive',
        'E_commerce',
        'Education',
        'Finance',
        'Food_Delivery',
        'Government_Service',
        'Hotel',
        'Insurance',
        'Medicine',
        'Real_Estate',
        'Technical_Support',
        'Travel'
    ],
    'Intelligent_Creation': [
        'Advertising',
        'Decoration',
        'E_commerce',
        'Education',
        'Finance',
        'Game',
        'Office',
        'Social'
    ]
}


def normalize_subcategory(task_folder_name: str) -> str:
    """
    Extract and normalize subcategory from task folder name.
    
    Examples:
        'Decoration-Chrismas' -> 'Decoration'
        'Ecommence-After-sales_Complaint' -> 'E_commerce'
        'Technical_Support-Air_Conditioner' -> 'Technical_Support'
        'Goverment_Historical_Document' -> 'Government_Service'
    """
    # Extract prefix before first dash
    if '-' in task_folder_name:
        prefix = task_folder_name.split('-')[0]
    else:
        prefix = task_folder_name.split('_')[0]
    
    # Normalize common variations
    normalization_map = {
        'Decoration': 'Decoration',
        'Ecommence': 'E_commerce',
        'Education': 'Education',
        'Finance': 'Finance',
        'Food': 'Food_Delivery',
        'Goverment': 'Government_Service',
        'Hotel': 'Hotel',
        'Insurance': 'Insurance',
        'Medicine': 'Medicine',
        'Real': 'Real_Estate',
        'Technical': 'Technical_Support',
        'Travel': 'Travel',
        'Automotive': 'Automotive',
        'Advertising': 'Advertising',
        'Game': 'Game',
        'Office': 'Office',
        'Social': 'Social'
    }
    
    # Try to match prefix
    for key, value in normalization_map.items():
        if prefix.startswith(key):
            return value
    
    return prefix


def get_category_from_path(path: Path) -> str:
    """
    Extract category from path.
    Example: 'Customer_Service_LIU' -> 'Customer_Service'
    """
    parent_name = path.parent.parent.name
    if parent_name.startswith('Customer_Service'):
        return 'Customer_Service'
    elif parent_name.startswith('Intelligent_Creation'):
        return 'Intelligent_Creation'
    else:
        return 'Other'


def load_mcp_tools_count(mcp_details_path: Path) -> Dict[str, int]:
    """
    Load MCP server tool counts from mcp_details_summary.json
    
    Returns a dictionary mapping server_name to tools_count
    """
    tools_count_map = {}
    
    try:
        with open(mcp_details_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    server_info = json.loads(line)
                    server_name = server_info.get('server_name', '')
                    tools_count = server_info.get('tools_count', 0)
                    tools_count_map[server_name] = tools_count
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        print(f"Warning: Could not load MCP details: {e}")
    
    return tools_count_map


def calculate_task_tools_count(task_config: Dict, mcp_tools_map: Dict[str, int]) -> int:
    """
    Calculate total number of tools needed for a task.
    
    Counts:
    - Each MCP server's tool count
    - Each local tool as 1 tool
    """
    total_tools = 0
    
    # Count MCP server tools
    mcp_servers = task_config.get('needed_mcp_servers', [])
    for server in mcp_servers:
        total_tools += mcp_tools_map.get(server, 0)
    
    # Count local tools (each counts as 1)
    local_tools = task_config.get('needed_local_tools', [])
    total_tools += len(local_tools)
    
    return total_tools


def analyze_tasks(tasks_dir: Path, mcp_details_path: Path) -> Dict:
    """
    Analyze all tasks in the tasks directory.
    """
    # Load MCP tools count
    mcp_tools_map = load_mcp_tools_count(mcp_details_path)
    
    stats = {
        'categories': defaultdict(lambda: {
            'total_tasks': 0,
            'subcategories': defaultdict(int)
        }),
        'total_tasks': 0,
        'difficulties': defaultdict(int),
        'tools_per_task': []
    }
    
    # Find all task_config.json files
    task_configs = list(tasks_dir.glob('*/*/task_config.json'))
    
    print(f"Found {len(task_configs)} task configuration files")
    print(f"Loaded tool counts for {len(mcp_tools_map)} MCP servers\n")
    
    for config_path in task_configs:
        try:
            # Read task config
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Extract information
            task_folder_name = config_path.parent.name
            category = get_category_from_path(config_path)
            
            # Skip non-standard categories
            if category == 'Other':
                continue
            
            # Normalize subcategory
            subcategory = normalize_subcategory(task_folder_name)
            
            # Get difficulty
            difficulty = config.get('meta', {}).get('task_difficulty', 'unknown')
            
            # Calculate tools count
            tools_count = calculate_task_tools_count(config, mcp_tools_map)
            
            # Update statistics
            stats['categories'][category]['total_tasks'] += 1
            stats['categories'][category]['subcategories'][subcategory] += 1
            stats['total_tasks'] += 1
            stats['difficulties'][difficulty] += 1
            stats['tools_per_task'].append(tools_count)
            
        except Exception as e:
            print(f"Error processing {config_path}: {e}")
    
    return stats


def print_statistics(stats: Dict):
    """
    Print formatted statistics.
    """
    print("=" * 100)
    print("TASK STATISTICS SUMMARY")
    print("=" * 100)
    print()
    
    # Overall statistics
    print(f"📊 Total Tasks: {stats['total_tasks']}")
    print()
    
    # Category and Subcategory breakdown
    print("=" * 100)
    print("CATEGORY AND SUBCATEGORY (DOMAIN) BREAKDOWN")
    print("=" * 100)
    print()
    
    # Collect all subcategory stats for overall percentage calculation
    all_subcategory_stats = []
    
    for category in sorted(stats['categories'].keys()):
        cat_stats = stats['categories'][category]
        print(f"📁 {category}")
        print(f"   Total Tasks: {cat_stats['total_tasks']}")
        print(f"   Subcategories: {len(cat_stats['subcategories'])}")
        print()
        
        # Subcategory breakdown
        print("   Subcategory (Domain) Distribution:")
        for subcategory in sorted(cat_stats['subcategories'].keys()):
            count = cat_stats['subcategories'][subcategory]
            percentage = (count / stats['total_tasks']) * 100
            print(f"      • {subcategory}: {count} tasks ({percentage:.1f}% of all tasks)")
            all_subcategory_stats.append((category, subcategory, count, percentage))
        
        print()
        print("-" * 100)
        print()
    
    # Overall subcategory distribution (sorted by count)
    print("=" * 100)
    print("OVERALL SUBCATEGORY (DOMAIN) DISTRIBUTION (Sorted by Task Count)")
    print("=" * 100)
    print()
    
    all_subcategory_stats.sort(key=lambda x: x[2], reverse=True)
    for category, subcategory, count, percentage in all_subcategory_stats:
        print(f"   • {subcategory} ({category}): {count} tasks ({percentage:.1f}%)")
    
    print()
    print("-" * 100)
    print()
    
    # Overall difficulty distribution
    print("=" * 100)
    print("OVERALL DIFFICULTY DISTRIBUTION")
    print("=" * 100)
    print()
    
    for difficulty in ['easy', 'medium', 'hard']:
        count = stats['difficulties'].get(difficulty, 0)
        if count > 0:
            percentage = (count / stats['total_tasks']) * 100
            print(f"   • {difficulty.capitalize()}: {count} tasks ({percentage:.1f}%)")
    
    unknown = stats['difficulties'].get('unknown', 0)
    if unknown > 0:
        percentage = (unknown / stats['total_tasks']) * 100
        print(f"   • Unknown: {unknown} tasks ({percentage:.1f}%)")
    
    print()
    print("-" * 100)
    print()
    
    # Tool usage statistics
    print("=" * 100)
    print("TOOL USAGE STATISTICS")
    print("=" * 100)
    print()
    
    if stats['tools_per_task']:
        min_tools = min(stats['tools_per_task'])
        max_tools = max(stats['tools_per_task'])
        avg_tools = sum(stats['tools_per_task']) / len(stats['tools_per_task'])
        
        print(f"   • Minimum tools per task: {min_tools}")
        print(f"   • Maximum tools per task: {max_tools}")
        print(f"   • Average tools per task: {avg_tools:.2f}")
    else:
        print("   No tool usage data available")
    
    print()
    print("=" * 100)


def main():
    """Main function."""
    script_dir = Path(__file__).parent
    tasks_dir = script_dir.parent.parent / 'tasks'
    mcp_details_path = script_dir.parent.parent / 'server_tools' / 'mcp_details_summary.json'
    
    if not tasks_dir.exists():
        print(f"Error: Tasks directory not found at {tasks_dir}")
        return
    
    if not mcp_details_path.exists():
        print(f"Warning: MCP details file not found at {mcp_details_path}")
        print("Tool count statistics will be unavailable.\n")
    
    print(f"Analyzing tasks in: {tasks_dir}")
    print(f"Using MCP details from: {mcp_details_path}")
    print()
    
    stats = analyze_tasks(tasks_dir, mcp_details_path)
    print_statistics(stats)


if __name__ == '__main__':
    main()
