def calculate_model_costs():
    # 1. 准备数据：包含每个模型的平均 input token、output token，以及价格策略
    # 价格单位：美元 / 每百万 tokens (1M = 1,000,000)
    models_data = {
        "glm-4.6v": {
            "input": 439045.29, "output": 3511.61, 
            "type": "flat", "in_price": 0.3, "out_price": 0.9
        },
        "qwen3.5-plus": {
            "input": 554479.41, "output": 4606.79, 
            "type": "tiered", "threshold": 256000, 
            "in_min": 0.26, "in_max": 0.325, 
            "out_min": 1.56, "out_max": 1.96
        },
        "MiniMax-M2.5": {
            "input": 679275.26, "output": 4407.45, 
            "type": "flat", "in_price": 0.3, "out_price": 1.2
        },
        "claude-haiku-4.5": {
            "input": 237618.27, "output": 6359.39, 
            "type": "flat", "in_price": 1.0, "out_price": 5.0
        },
        "gpt-4o": {
            "input": 132711.96, "output": 952.69, 
            "type": "flat", "in_price": 2.5, "out_price": 10.0
        },
        "kimi-k2.5": {
            "input": 664436.70, "output": 3913.20, 
            "type": "flat", "in_price": 0.6, "out_price": 3.0
        },
        "gpt-5.2": {
            "input": 321141.31, "output": 1530.68, 
            "type": "flat", "in_price": 1.75, "out_price": 14.0
        },
        "gpt-5": {
            "input": 600936.66, "output": 19114.83, 
            "type": "flat", "in_price": 1.25, "out_price": 10.0
        },
        "claude-sonnet-4.6": {
            "input": 364427.46, "output": 5710.97, 
            "type": "tiered", "threshold": 200000, 
            "in_min": 3.0, "in_max": 6.0, 
            "out_min": 15.0, "out_max": 22.5
        },
        "claude-opus-4.6": {
            "input": 325051.12, "output": 4654.97, 
            "type": "tiered", "threshold": 200000, 
            "in_min": 5.0, "in_max": 10.0, 
            "out_min": 25.0, "out_max": 37.5
        },
        "gemini3pro": {
            "input": 1298903.31, "output": 1628.30, 
            "type": "flat", "in_price": 2.0, "out_price": 12.0
        },
        "gemini31pro": {
            "input": 1504506.79, "output": 2067.14, 
            "type": "flat", "in_price": 2.0, "out_price": 12.0
        }
    }

    results = []

    # 2. 遍历每一个模型进行成本计算
    for name, config in models_data.items():
        inp = config["input"]
        out = config["output"]
        
        # 固定计费模式计算逻辑
        if config["type"] == "flat":
            cost_in = (inp / 1_000_000) * config["in_price"]
            cost_out = (out / 1_000_000) * config["out_price"]
            
        # 阶梯计费模式计算逻辑
        elif config["type"] == "tiered":
            th = config["threshold"]
            
            # Input 成本计算：判断是否超过阈值边界
            if inp > th:
                cost_in = (th / 1_000_000) * config["in_min"] + ((inp - th) / 1_000_000) * config["in_max"]
            else:
                cost_in = (inp / 1_000_000) * config["in_min"]
                
            # Output 成本计算：判断是否超过阈值边界
            if out > th:
                cost_out = (th / 1_000_000) * config["out_min"] + ((out - th) / 1_000_000) * config["out_max"]
            else:
                cost_out = (out / 1_000_000) * config["out_min"]
                
        total_cost = cost_in + cost_out
        
        results.append({
            "Model Name": name,
            "Input Tokens": inp,
            "Output Tokens": out,
            "Input Cost ($)": cost_in,
            "Output Cost ($)": cost_out,
            "Total Cost ($)": total_cost
        })

    # 3. 按总成本从低到高进行排序
    results.sort(key=lambda x: x["Total Cost ($)"])

    # 4. 打印格式化输出结果
    print("=" * 105)
    print(f"{'Model Name':<20} | {'Input Tokens':>12} | {'Output Tokens':>13} | {'In Cost($)':>11} | {'Out Cost($)':>11} | {'Total Cost($)':>13}")
    print("-" * 105)
    
    for r in results:
        print(f"{r['Model Name']:<20} | {r['Input Tokens']:>12,.0f} | {r['Output Tokens']:>13,.0f} | "
              f"${r['Input Cost ($)']:>10.4f} | ${r['Output Cost ($)']:>10.4f} | ${r['Total Cost ($)']:>12.4f}")
    
    print("=" * 105)

if __name__ == "__main__":
    calculate_model_costs()