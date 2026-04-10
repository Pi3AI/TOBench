#!/usr/bin/env python3
"""
统计任务通过率、难度分布和资源消耗的脚本
"""

import os
import re
import json
from pathlib import Path
from collections import defaultdict
import argparse


def parse_task_status_from_dir(task_dir, execution_report_data=None):
    """从任务目录或执行报告解析状态"""
    task_name = task_dir.name
    
    # Priority 1: Check execution_report.txt if data is provided
    if execution_report_data and task_name in execution_report_data:
        status_str = execution_report_data[task_name]
        if status_str == "COMPLETED":
            return True, "COMPLETED"
        elif status_str == "FAILED":
            return False, "FAILED"
        elif status_str == "NONE":
            return None, "NONE"
        # If status_str contains "FAILED (Code: 1)", it's still FAILED
        elif "FAILED" in status_str:
            return False, "FAILED"

    status_file = task_dir / 'status.json'
    eval_res_file = task_dir / 'eval_res.json'
    
    if not status_file.exists():
        return None, "MISSING_STATUS"

    try:
        with open(status_file, 'r') as f:
            status_data = json.load(f)
    except:
        return False, "STATUS_READ_ERROR"

    # 检查 eval_res.json
    passed = False
    status_code = "FAILED"
    
    if eval_res_file.exists():
        try:
            with open(eval_res_file, 'r') as f:
                eval_data = json.load(f)
                pass_val = eval_data.get('pass')
                if pass_val is True:
                    passed = True
                    status_code = "COMPLETED"
                elif pass_val is False:
                    passed = False
                    status_code = "FAILED"
                elif pass_val is None:
                    passed = None
                    status_code = "NONE"
                else:
                    # other cases
                    if status_data.get('running') == 'max_turn_exceeded':
                         status_code = "TIMED_OUT"
                    else:
                         status_code = "FAILED"
        except:
             status_code = "EVAL_READ_ERROR"
    else:
        # 没有 eval_res.json，检查 status.json
        running_status = status_data.get('running')
        if running_status == 'max_turn_exceeded' or running_status == 'timeout':
            status_code = "TIMED_OUT"
        elif running_status == 'failed':
            status_code = "FAILED"
        elif status_data.get('evaluation') is False:
            status_code = "FAILED"
        else:
            status_code = "UNKNOWN"

    return passed, status_code


def parse_task_config(config_path):
    """解析task_config.json，返回任务元数据"""
    with open(config_path, 'r') as f:
        config = json.load(f)
    return config.get('meta', {})


def parse_category_from_task_name(task_name):
    """从任务名称中解析category和subcategory"""
    # 任务名称格式: Category-Subcategory_TaskName 或 Category-TaskName 或 Category_Subcategory_TaskName
    # 先尝试按连字符分割
    parts = task_name.split('-', 1)
    if len(parts) < 2:
        # 如果没有连字符，尝试按下划线分割
        parts = task_name.split('_', 1)
        if len(parts) < 2:
            return 'unknown', 'unknown'
    
    category = parts[0]
    
    # 检查是否有subcategory (第二个部分包含下划线)
    if '_' in parts[1]:
        subcategory_parts = parts[1].split('_', 1)
        subcategory = subcategory_parts[0]
    else:
        subcategory = parts[1]
    
    return category, subcategory


def get_category_mapping(category):
    """将原始category映射到用户指定的5个类别"""
    category_mapping = {
        'Medicine': 'Medicine (Customer_Service)',
        'Ecommence': 'E_commerce (Customer_Service)',
        'Food_Delivery': 'Food_Delivery (Customer_Service)',
        'Goverment': 'Government_Service (Customer_Service)',
        'Social': 'Social (Intelligent_Creation)'
    }
    return category_mapping.get(category, f'{category} (Unknown)')


def parse_run_log(log_path):
    """解析run.log，提取工具调用次数和token消耗"""
    try:
        with open(log_path, 'r') as f:
            content = f.read()
            # 匹配 Key statistics 行
            match = re.search(r"Key statistics: \{.*?'tool_calls': (\d+).*?'total_tokens': (\d+)", content, re.DOTALL)
            if match:
                return {
                    'tool_calls': int(match.group(1)),
                    'total_tokens': int(match.group(2))
                }
    except Exception as e:
        print(f"Warning: Failed to parse {log_path}: {e}")
    return None


def parse_execution_report(report_path):
    """解析 execution_report.txt 获取任务状态"""
    status_map = {}
    if not report_path.exists():
        return status_map
    
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            for line in f:
                # 匹配格式: [timestamp] Task-Name: STATUS
                match = re.search(r'\]\s+([^:]+):\s+([A-Z\s\(\):0-9]+)', line)
                if match:
                    task_name = match.group(1).strip()
                    status_str = match.group(2).strip()
                    # 简化状态
                    if "COMPLETED" in status_str:
                        status_map[task_name] = "COMPLETED"
                    elif "FAILED" in status_str:
                        status_map[task_name] = "FAILED"
                    elif "NONE" in status_str:
                        status_map[task_name] = "NONE"
    except Exception as e:
        print(f"Warning: Failed to parse execution report {report_path}: {e}")
    
    return status_map


def main():
    parser = argparse.ArgumentParser(description='统计任务通过率、难度分布和资源消耗')
    parser.add_argument('--base_dir', default='gemini3pro', help='基础目录（如gemini3pro）')
    parser.add_argument('--tasks_dir', default='tasks', help='tasks目录路径')
    parser.add_argument('--output', default='statistics_report.txt', help='输出报告文件')
    args = parser.parse_args()

    base_dir = Path(args.base_dir)
    tasks_dir = Path(args.tasks_dir)

    # 统计数据结构
    all_tasks = {}  # {task_name: {'status': bool, 'difficulty': str, 'category': str, 'subcategory': str}}
    difficulty_stats = defaultdict(lambda: {'total': 0, 'passed': 0})  # {difficulty: {total, passed}}
    category_stats = defaultdict(lambda: {'total': 0, 'passed': 0})  # {category: {total, passed}}
    resource_stats = []  # [{'task_name': str, 'tool_calls': int, 'total_tokens': int}]

    # 主类别×难度统计
    # 主类别: Customer_Service, Intelligent_Creation
    # 难度: easy, medium, hard
    category_difficulty_stats = defaultdict(lambda: defaultdict(lambda: {'total': 0, 'passed': 0}))

    print(f"Scanning base directory: {base_dir}")

    # 遍历所有子文件夹 (Category folders)
    for subdir in base_dir.iterdir():
        if not subdir.is_dir():
            continue
        
        # Skip output dirs that are obviously not category folders if necessary, 
        # but for now assume all dirs in base_dir might contain tasks.
        
        print(f"Scanning {subdir.name}...")
        
        # 尝试在该子目录下查找 execution_report.txt
        execution_report_path = subdir / 'execution_report.txt'
        execution_report_data = parse_execution_report(execution_report_path)
        if execution_report_data:
            print(f"  Found execution report with {len(execution_report_data)} entries")

        # 遍历Category文件夹下的每个任务文件夹
        for task_dir in subdir.iterdir():
            if not task_dir.is_dir():
                continue
            
            task_name = task_dir.name
            
            # 检查是否是任务目录 (有 status.json)
            if not (task_dir / 'status.json').exists():
                continue

            passed, status_code = parse_task_status_from_dir(task_dir, execution_report_data)
            if status_code == "MISSING_STATUS":
                continue

            # 查找对应的task_config.json
            task_config_path = None
            # 优先在 tasks_dir/subdir.name/task_name 下找
            potential_path = tasks_dir / subdir.name / task_name / 'task_config.json'
            if potential_path.exists():
                task_config_path = potential_path
            else:
                # 否则全局搜索 (可能会慢，且可能重名)
                for config_file in tasks_dir.glob(f'**/{task_name}/task_config.json'):
                    task_config_path = config_file
                    break

            # 先设置默认值，避免未赋值分支导致异常
            category = 'unknown'
            subcategory = 'unknown'

            # 优先从父目录名提取主类别
            if 'Customer_Service' in subdir.name:
                category = 'Customer_Service'
                # Customer_Service 下尝试从任务名提取子类别
                _, subcategory = parse_category_from_task_name(task_name)
            elif 'Intelligent_Creation' in subdir.name:
                category = 'Intelligent_Creation'
                # 提取子类别（如TAN, LAN等）
                parts = subdir.name.split('_')
                if len(parts) >= 3:
                    subcategory = '_'.join(parts[2:])
                else:
                    subcategory = 'unknown'
            else:
                # 如果无法从父目录名提取，尝试从任务名称解析
                category, subcategory = parse_category_from_task_name(task_name)

            # 解析task_config.json获取难度
            if not task_config_path:
                print(f"  Warning: task_config.json not found for {task_name}")
                difficulty = 'unknown'
            else:
                # 解析task_config.json
                meta = parse_task_config(task_config_path)
                difficulty = meta.get('task_difficulty', 'unknown')
                # 标准化难度值为小写
                difficulty = difficulty.lower() if difficulty else 'unknown'

            # 保存任务信息
            all_tasks[task_name] = {
                'status': passed,
                'status_code': status_code,
                'difficulty': difficulty,
                'category': category,
                'subcategory': subcategory
            }

            if status_code == "NONE":
                print(f"DEBUG: Task '{task_name}' in '{subdir.name}' has status 'NONE' (eval_res['pass'] is null/missing)")

            # 更新难度统计
            if status_code != "NONE":
                difficulty_stats[difficulty]['total'] += 1
                if passed:
                    difficulty_stats[difficulty]['passed'] += 1

            # 更新类别统计
            category_key = f"{category} ({subcategory})"
            if status_code != "NONE":
                category_stats[category_key]['total'] += 1
                if passed:
                    category_stats[category_key]['passed'] += 1

            # 更新主类别×难度统计
            if category in ['Customer_Service', 'Intelligent_Creation']:
                if status_code != "NONE":
                    category_difficulty_stats[category][difficulty]['total'] += 1
                    if passed:
                        category_difficulty_stats[category][difficulty]['passed'] += 1

            # 解析run.log获取资源消耗
            run_log = task_dir / 'run.log'
            if run_log.exists():
                resource_data = parse_run_log(run_log)
                if resource_data:
                    resource_stats.append({
                        'task_name': task_name,
                        'tool_calls': resource_data['tool_calls'],
                        'total_tokens': resource_data['total_tokens']
                    })

    # 计算总体通过率
    # 排除 status_code 为 "NONE" 的任务
    valid_tasks = {name: info for name, info in all_tasks.items() if info['status_code'] != "NONE"}
    total_tasks = len(valid_tasks)
    total_passed = sum(1 for task in valid_tasks.values() if task['status'])
    overall_pass_rate = (total_passed / total_tasks * 100) if total_tasks > 0 else 0

    # 生成报告
    report = []
    report.append("=" * 80)
    report.append("任务执行统计报告")
    report.append("=" * 80)
    report.append("")

    # 总体统计
    report.append("【总体统计】")
    report.append(f"总任务数 (不含NONE): {total_tasks}")
    report.append(f"通过任务数: {total_passed}")
    report.append(f"失败任务数: {total_tasks - total_passed}")
    report.append(f"总体通过率: {overall_pass_rate:.2f}%")
    report.append(f"被排除的NONE任务数: {len(all_tasks) - total_tasks}")
    report.append("")

    # 按难度统计
    report.append("【按难度统计】")
    for difficulty in ['easy', 'medium', 'hard']:
        if difficulty in difficulty_stats:
            stats = difficulty_stats[difficulty]
            pass_rate = (stats['passed'] / stats['total'] * 100) if stats['total'] > 0 else 0
            report.append(f"{difficulty.capitalize()}: {stats['passed']}/{stats['total']} ({pass_rate:.2f}%)")
    report.append("")

    # 按主类别×难度统计
    report.append("【按主类别和难度统计】")
    main_categories = ['Customer_Service', 'Intelligent_Creation']
    for category in main_categories:
        report.append(f"\n{category}:")
        for difficulty in ['easy', 'medium', 'hard']:
            if difficulty in category_difficulty_stats[category]:
                stats = category_difficulty_stats[category][difficulty]
                if stats['total'] > 0:
                    pass_rate = (stats['passed'] / stats['total'] * 100)
                    report.append(f"  {difficulty.capitalize()}: {stats['passed']}/{stats['total']} ({pass_rate:.2f}%)")
    report.append("")

    # 资源消耗统计
    report.append("【资源消耗统计】")
    if resource_stats:
        total_tool_calls = sum(r['tool_calls'] for r in resource_stats)
        total_tokens = sum(r['total_tokens'] for r in resource_stats)
        avg_tool_calls = total_tool_calls / len(resource_stats)
        avg_tokens = total_tokens / len(resource_stats)

        report.append(f"总工具调用次数: {total_tool_calls}")
        report.append(f"平均工具调用次数: {avg_tool_calls:.2f}")
        report.append(f"总Token消耗: {total_tokens}")
        report.append(f"平均Token消耗: {avg_tokens:.2f}")
        report.append("")
        report.append("各任务详情:")
        for r in resource_stats:
            task_name = r['task_name']
            task_info = all_tasks.get(task_name, {})
            category = task_info.get('category', 'unknown')
            difficulty = task_info.get('difficulty', 'unknown')
            status = '通过' if task_info.get('status') else '失败'
            report.append(f"  {task_name}: category={category}, difficulty={difficulty}, status={status}, tool_calls={r['tool_calls']}, tokens={r['total_tokens']}")
    else:
        report.append("无资源消耗数据")
    report.append("")

    # 保存报告
    report_text = '\n'.join(report)
    with open(args.output, 'w') as f:
        f.write(report_text)

    print(f"\n报告已保存到: {args.output}")
    print("\n" + report_text)


if __name__ == '__main__':
    main()
