#!/usr/bin/env python3
"""
检测文件夹中的 run.log 文件是否包含指定的统计参数
"""

import os
import re
import argparse
from pathlib import Path
from typing import Dict, List, Optional


# 需要检测的参数列表
REQUIRED_PARAMS = [
    'total_turns',
    'total_messages',
    'tool_calls',
    'truncations',
    'user_input_turns',
    'assistant_turns',
    'interaction_turns',
    'agent_llm_requests',
    'total_tokens',
    'input_tokens',
    'output_tokens'
]


def extract_key_statistics(log_content: str) -> Optional[Dict[str, int]]:
    """
    从日志内容中提取 Key statistics
    
    Returns:
        包含统计数据的字典，如果未找到则返回 None
    """
    # 匹配 "Key statistics: {'total_turns': 11, ...}" 这样的模式
    pattern = r"Key statistics:\s*\{([^}]+)\}"
    match = re.search(pattern, log_content)
    
    if not match:
        return None
    
    stats_str = match.group(1)
    
    # 解析键值对
    stats = {}
    for item in stats_str.split(','):
        item = item.strip()
        if ':' in item:
            key, value = item.split(':', 1)
            key = key.strip().strip("'\"")
            value = value.strip().strip("'\"")
            try:
                stats[key] = int(value)
            except ValueError:
                pass
    
    return stats


def check_log_file(log_path: Path) -> Dict[str, any]:
    """
    检查单个日志文件
    
    Returns:
        包含检查结果的字典
    """
    result = {
        'file': str(log_path),
        'exists': False,
        'has_key_statistics': False,
        'stats': None,
        'missing_params': [],
        'invalid_values': [],
        'all_params_present': False,
        'all_values_valid': False
    }
    
    if not log_path.exists():
        return result
    
    result['exists'] = True
    
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        stats = extract_key_statistics(content)
        
        if stats is None:
            result['has_key_statistics'] = False
            return result
        
        result['has_key_statistics'] = True
        result['stats'] = stats
        
        # 检查所有必需的参数是否存在
        missing_params = []
        for param in REQUIRED_PARAMS:
            if param not in stats:
                missing_params.append(param)
        
        result['missing_params'] = missing_params
        result['all_params_present'] = len(missing_params) == 0
        
        # 检查值是否有效
        invalid_values = []
        
        # total_tokens 不能为 0
        if 'total_tokens' in stats and stats['total_tokens'] == 0:
            invalid_values.append('total_tokens')
        
        # tool_calls 不能为 0
        if 'tool_calls' in stats and stats['tool_calls'] == 0:
            invalid_values.append('tool_calls')
        
        result['invalid_values'] = invalid_values
        result['all_values_valid'] = len(invalid_values) == 0
        
    except Exception as e:
        result['error'] = str(e)
    
    return result


def scan_folder(folder_path: str) -> List[Dict[str, any]]:
    """
    扫描文件夹中的所有 run.log 文件
    
    Returns:
        包含所有检查结果的列表
    """
    folder = Path(folder_path)
    
    if not folder.exists():
        print(f"错误: 文件夹不存在: {folder_path}")
        return []
    
    # 查找所有 run.log 文件
    log_files = list(folder.rglob("run.log"))
    
    if not log_files:
        print(f"警告: 在文件夹中未找到任何 run.log 文件: {folder_path}")
        return []
    
    print(f"找到 {len(log_files)} 个 run.log 文件")
    
    results = []
    for log_file in log_files:
        result = check_log_file(log_file)
        results.append(result)
    
    return results


def print_summary(results: List[Dict[str, any]]):
    """
    打印检查结果摘要
    """
    total_files = len(results)
    files_with_stats = sum(1 for r in results if r.get('has_key_statistics', False))
    files_complete = sum(1 for r in results if r.get('all_params_present', False))
    files_incomplete = files_with_stats - files_complete
    files_valid_values = sum(1 for r in results if r.get('all_values_valid', False))
    files_invalid_values = files_with_stats - files_valid_values
    
    print("\n" + "="*60)
    print("检查结果摘要")
    print("="*60)
    print(f"总文件数: {total_files}")
    print(f"包含 Key statistics 的文件: {files_with_stats}")
    print(f"参数完整的文件: {files_complete}")
    print(f"参数不完整的文件: {files_incomplete}")
    print(f"值有效的文件: {files_valid_values}")
    print(f"值无效的文件: {files_invalid_values}")
    
    if files_incomplete > 0:
        print("\n参数不完整的文件:")
        for result in results:
            if result.get('has_key_statistics') and not result.get('all_params_present'):
                print(f"  - {result['file']}")
                if result.get('missing_params'):
                    print(f"    缺少参数: {', '.join(result['missing_params'])}")
    
    if files_invalid_values > 0:
        print("\n值无效的文件:")
        for result in results:
            if result.get('has_key_statistics') and not result.get('all_values_valid'):
                print(f"  - {result['file']}")
                if result.get('invalid_values'):
                    print(f"    无效值: {', '.join(result['invalid_values'])}")
    
    print("="*60)


def print_detailed_results(results: List[Dict[str, any]]):
    """
    打印详细的检查结果
    """
    print("\n详细结果:")
    print("-" * 80)
    
    for i, result in enumerate(results, 1):
        print(f"\n[{i}] 文件: {result['file']}")
        
        if not result['exists']:
            print("  状态: 文件不存在")
            continue
        
        if not result.get('has_key_statistics'):
            print("  状态: 未找到 Key statistics")
            continue
        
        if result.get('all_params_present') and result.get('all_values_valid'):
            print("  状态: ✓ 所有参数完整且值有效")
        elif not result.get('all_params_present'):
            print("  状态: ✗ 参数不完整")
        elif not result.get('all_values_valid'):
            print("  状态: ✗ 值无效")
        
        if result.get('stats'):
            print("  统计数据:")
            for param in REQUIRED_PARAMS:
                value = result['stats'].get(param, 'N/A')
                print(f"    {param}: {value}")
        
        if result.get('missing_params'):
            print(f"  缺少参数: {', '.join(result['missing_params'])}")
        
        if result.get('invalid_values'):
            print(f"  无效值: {', '.join(result['invalid_values'])}")
        
        if result.get('error'):
            print(f"  错误: {result['error']}")


def main():
    parser = argparse.ArgumentParser(
        description='检测文件夹中的 run.log 文件是否包含指定的统计参数'
    )
    parser.add_argument(
        'folder_path',
        help='要扫描的文件夹路径'
    )
    parser.add_argument(
        '--detailed',
        action='store_true',
        help='显示详细的检查结果'
    )
    
    args = parser.parse_args()
    
    print(f"扫描文件夹: {args.folder_path}")
    
    results = scan_folder(args.folder_path)
    
    if not results:
        return
    
    # 准备输出内容
    output_lines = []
    
    # 添加摘要
    total_files = len(results)
    files_with_stats = sum(1 for r in results if r.get('has_key_statistics', False))
    files_complete = sum(1 for r in results if r.get('all_params_present', False))
    files_incomplete = files_with_stats - files_complete
    files_valid_values = sum(1 for r in results if r.get('all_values_valid', False))
    files_invalid_values = files_with_stats - files_valid_values
    
    output_lines.append("=" * 60)
    output_lines.append("检查结果摘要")
    output_lines.append("=" * 60)
    output_lines.append(f"总文件数: {total_files}")
    output_lines.append(f"包含 Key statistics 的文件: {files_with_stats}")
    output_lines.append(f"参数完整的文件: {files_complete}")
    output_lines.append(f"参数不完整的文件: {files_incomplete}")
    output_lines.append(f"值有效的文件: {files_valid_values}")
    output_lines.append(f"值无效的文件: {files_invalid_values}")
    
    if files_incomplete > 0:
        output_lines.append("\n参数不完整的文件:")
        for result in results:
            if result.get('has_key_statistics') and not result.get('all_params_present'):
                output_lines.append(f"  - {result['file']}")
                if result.get('missing_params'):
                    output_lines.append(f"    缺少参数: {', '.join(result['missing_params'])}")
    
    if files_invalid_values > 0:
        output_lines.append("\n值无效的文件:")
        for result in results:
            if result.get('has_key_statistics') and not result.get('all_values_valid'):
                output_lines.append(f"  - {result['file']}")
                if result.get('invalid_values'):
                    output_lines.append(f"    无效值: {', '.join(result['invalid_values'])}")
    
    output_lines.append("=" * 60)
    
    # 添加详细结果
    output_lines.append("\n详细结果:")
    output_lines.append("-" * 80)
    
    for i, result in enumerate(results, 1):
        output_lines.append(f"\n[{i}] 文件: {result['file']}")
        
        if not result['exists']:
            output_lines.append("  状态: 文件不存在")
            continue
        
        if not result.get('has_key_statistics'):
            output_lines.append("  状态: 未找到 Key statistics")
            continue
        
        if result.get('all_params_present') and result.get('all_values_valid'):
            output_lines.append("  状态: ✓ 所有参数完整且值有效")
        elif not result.get('all_params_present'):
            output_lines.append("  状态: ✗ 参数不完整")
        elif not result.get('all_values_valid'):
            output_lines.append("  状态: ✗ 值无效")
        
        if result.get('stats'):
            output_lines.append("  统计数据:")
            for param in REQUIRED_PARAMS:
                value = result['stats'].get(param, 'N/A')
                output_lines.append(f"    {param}: {value}")
        
        if result.get('missing_params'):
            output_lines.append(f"  缺少参数: {', '.join(result['missing_params'])}")
        
        if result.get('invalid_values'):
            output_lines.append(f"  无效值: {', '.join(result['invalid_values'])}")
        
        if result.get('error'):
            output_lines.append(f"  错误: {result['error']}")
    
    # 确保输出目录存在
    output_dir = Path("tmp")
    output_dir.mkdir(exist_ok=True)
    
    # 写入文件
    output_file = output_dir / "check_run.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n结果已保存到: {output_file}")
    
    # 打印到控制台
    print('\n'.join(output_lines))
    
    # 返回退出码
    files_complete_and_valid = sum(1 for r in results if r.get('all_params_present', False) and r.get('all_values_valid', False))
    
    if files_complete_and_valid == files_with_stats and files_with_stats > 0:
        print("\n✓ 所有文件的参数都完整且值有效")
        exit(0)
    else:
        print("\n✗ 部分文件的参数不完整或值无效")
        exit(1)


if __name__ == "__main__":
    main()
