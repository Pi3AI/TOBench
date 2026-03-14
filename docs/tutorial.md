## 1. 环境

服务器登录

```bash
 ssh -i "/mnt/e/MyProjects/ToolCalling/envs/v2m_us_west2_v2.pem" ubuntu@54.189.143.120
 ssh -i "C:\Users\LIUZhiqiang\.ssh\v2m_us_west2_v2.pem" ubuntu@54.189.143.120
```

### 1.1 Python环境

#### 1.1.1 使用UV进行环境管理

支持单个python环境集成其他python环境，进而在单个项目内部安装多个MCP server环境，尤其是CLI 工具隔离安装

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh

uv venv .venv --python 3.12
source .venv/bin/activate
export PYTHONPATH="$PWD:$PYTHONPATH"

# install Node.js, npm to use java based interface mcp 
# check status: npm -v; node -v; nvm -V
bash ./scripts/env/mcp_env_install.sh

uv pip install -r requirements.txt
```

### 1.2 MCP environments

#### 1.2.1 获取Google API

Step 1: Google Cloud Console Setup

1. Go to the [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the "Custom Search API" in https://console.cloud.google.com/apis/library
4. Go to "Credentials" → "Create Credentials" → "API Key"，https://console.cloud.google.com/apis/credentials
5. Copy your API key

Step 2: Custom Search Engine Setup

1. Go to [Google Custom Search Engine](https://cse.google.com/cse/)
2. Click "Add" to create a new search engine
3. Enter the sites you want to search (or leave blank for entire web)
4. Give your search engine a name
5. Click "Create"
6. Go to "Setup" → "Basics" and copy your "Search engine ID"

Step 3: Configure Search Engine (Optional)

- Search the entire web: Leave "Sites to search" empty
- Search specific sites: Add domains like `github.com`, `stackoverflow.com`
- Advanced settings: Configure language, region, and other preferences



#### 1.2.3 安装MCP server

安装MCP 工具

```bash
uv run python server_tools/check_installation.py 
```

1. 从PyPI拉取工具，并且从使用uv进行隔离安装

```bash
uv tool install office-powerpoint-mcp-server@2.0.6 
uv tool install mcp-server-calculator@0.2.0
uv tool install arxiv-mcp-server
uvx tool install pdf-tools-mcp
uv tool install yfinance-mcp-server@1.0.4
uv tool install mcp-server-git@2025.11.25
uv tool install mcp-server-fetch
```

2. github项目，需要uv sync

```bash
cd server_tools/local_servers/asr_mcp_server
uv sync
cd ../..

# edge-tts edition should be the latest in "server_tools/local_servers/edge_tts_mcp_server/pyproject.toml"  if you encounter the 403 error  
cd server_tools/local_servers/edge_tts_mcp_server
uv sync
cd ../..

server_tools/local_servers/excel-mcp-server
uv sync
cd ../..

cd server_tools/local_servers/Google-Search-MCP
npm install
npm run build
cd ../..

cd server_tools/local_servers/image-processing-toolkits
uv sync
cd ../..

cd server_tools/local_servers/mcp_weather_server
uv sync
cd ../..

cd server_tools/local_servers/mcp-google-images-search
npm install
npm run build
cd ../..

cd server_tools/local_servers/pdf_mcp_server-0.1.2
uv sync
cd ../..

cd server_tools/local_servers/seedream-image-mcp
uv sync
cd ../..

cd server_tools/local_servers/servers/src/filesystem
npm install
npm run build
cd ../..

cd server_tools/local_servers/video-audio-mcp
sudo apt-get update && sudo apt-get install -y libjpeg-dev zlib1g-dev
uv sync
cd ../..

cd server_tools/local_servers/youtube-mcp-server
npm install
npm run build
cd ../..

# 防止Node版本回退
bash ./scripts/env/mcp_env_install.sh
```

#### 1.1.4 安装底层支持

```bash
# linux office dependencies, for word, ppt and excel mcp
sudo apt update
sudo apt install libreoffice

# chromium dependency, for playwright_with_chunk mcp
PLAYWRIGHT_BROWSERS_PATH=</absolute/path/to/chromium/software/path/>/ms-playwright npx -y playwright install chromium --with-deps
# then change the chromium path in "--executable-path" param and "env" param, see `server_tools/common/playwright_with_chunk.yaml`
```



#### 1.1.4 测试mcp状态

所有mcp server是否能够正常运行

```bash
uv run python server_tools/check_installation.py
```



## 2. 任务蒸馏

宏观流程

- 按照场景多级分类、MCP server、确定测试case
- 按照case确定用户输入prompt，多模态数据要求，正确完成轨迹
- 输出结果的判定选择

操作（你们无需重复运行！！）：

```bash
uv run python collect_info/distill/main.py
```



### 2.1 多模态场景

| 大类场景 | 智能创作 | 智能创作 | 智能创作 | 智能创作 |
| -------- | :------: | :------: | -------- | -------- |
| 子领域   |   电商   |   金融   | 教育     | 科技     |
|          |          |          |          |          |

#### 2.1.1 场景启发

## 场景设计

| Category          | Subcategory                            | 多模态元素                            | Domain | MCP  |
| ----------------- | :------------------------------------- | :------------------------------------ | ------ | ---- |
| AI Custom Service | **E-commerce After-sales** (电商售后)  | 商品破损照片、包装问题图、退货单据    |        |      |
|                   | **Insurance Claims** (保险理赔)        | 事故现场照片、损坏物品图、医疗单据PDF |        |      |
|                   | **Technical Support** (技术支持)       | 错误截图、设备故障照片、操作录屏      |        |      |
|                   | **Healthcare Consultation** (医疗咨询) | 症状照片、检查报告图、处方单          |        |      |
|                   | **Automotive Service** (汽车服务)      | 车损照片、维修记录、保养单据          |        |      |
|                   | **Real Estate** (房产咨询)             | 房屋照片、户型图PDF、合同文档         |        |      |
|                   | **Food Delivery** (餐饮外卖)           | 餐品问题照片、订单截图、包装图        |        |      |
|                   | **Banking/Finance** (金融客服)         | 身份证照片、账单截图、转账凭证        |        |      |
|                   | **Education** (教育)                   |                                       |        |      |

| 子类             | Domain         | 描述                   | 候选MCP                                                      |
| :--------------- | :------------- | :--------------------- | :----------------------------------------------------------- |
| **技术支持**     | 软件故障排查   | 错误截图+日志+手册诊断 | pdf-tools, google-search, notion, filesystem, rapidocr-mcp   |
|                  | 硬件问题诊断   | 设备照片识别故障       | rapidocr-mcp, Image-Processing-Toolkits, google-search, notion, filesystem |
|                  | 配置指南生成   | 生成文档+语音版        | word, pdf-tools, filesystem, google-search, edge-tts-mcp     |
| **电商售后**     | 商品破损鉴定   | 照片评估+工单记录      | rapidocr-mcp, Image-Processing-Toolkits, notion, google-search, filesystem |
|                  | 订单纠纷处理   | 发票收据核验           | notion, pdf-tools, rapidocr-mcp, filesystem, word            |
|                  | 退换货流程处理 | 照片+物流单据          | notion, filesystem, pdf-tools, Image-Processing-Toolkits, edge-tts-mcp |
| **保险理赔**     | 事故现场记录   | 照片+GPS+报告          | rapidocr-mcp, Image-Processing-Toolkits, google_map, notion, pdf-tools |
|                  | 医疗费用核实   | 账单病历核验           | pdf-tools, rapidocr-mcp, notion, google-search, filesystem   |
|                  | 财产损失评估   | 损坏照片+位置          | Image-Processing-Toolkits, rapidocr-mcp, google_map, notion, pdf-tools |
| **医疗健康咨询** | 症状图片分析   | 照片分析+指导          | Image-Processing-Toolkits, rapidocr-mcp, google-search, notion, arxiv-mcp-server |
|                  | 处方单核验     | 处方识别+用药          | rapidocr-mcp, pdf-tools, google-search, notion, filesystem   |
|                  | 检验报告解读   | 报告解读               | pdf-tools, rapidocr-mcp, google-search, notion, edge-tts-mcp |
| **汽车服务**     | 车辆损伤评估   | 车损照片评估           | Image-Processing-Toolkits, rapidocr-mcp, google-search, notion, google_map |
|                  | 保养记录管理   | 记录+提醒              | notion, pdf-tools, filesystem, google-search, word           |
|                  | 道路救援协调   | 定位+救援              | google_map, notion, google-search, time, edge-tts-mcp        |
| **房产咨询**     | 房源信息咨询   | 照片+位置              | google_map, Image-Processing-Toolkits, notion, google-search, pdf-tools |
|                  | 合同审查协助   | 合同文件审查           | pdf-tools, rapidocr-mcp, notion, google-search, word         |
|                  | 房产估价支持   | 市场数据+估价          | google_map, google-search, notion, pdf-tools, yfinance-mcp-server |
| **餐饮外卖**     | 订单问题处理   | 餐品照片+小票          | Image-Processing-Toolkits, rapidocr-mcp, notion, google_map, google-search |
|                  | 餐厅投诉处理   | 图片证据整理           | notion, google-search, Image-Processing-Toolkits, filesystem, edge-tts-mcp |
|                  | 配送追踪支持   | 实时追踪+ETA           | google_map, notion, time, google-search, filesystem          |
| **银行金融**     | 交易纠纷处理   | 账单流水核验           | pdf-tools, rapidocr-mcp, notion, google-search, yfinance-mcp-server |
|                  | 账户身份验证   | 证件照片核验           | rapidocr-mcp, pdf-tools, notion, filesystem, Image-Processing-Toolkits |
|                  | 投资理财咨询   | 行情+产品信息          | yfinance-mcp-server, google-search, notion, pdf-tools, pptx  |
| **教育培训**     | 课程素材制作   | PPT+配图               | pptx, Image_Generation_Server, youtube, arxiv-mcp-server, filesystem |
|                  | 教学视频总结   | 字幕+笔记+语音         | youtube-transcript, youtube, notion, word, edge-tts-mcp      |
|                  | 学术论文辅助   | 文献检索+引用          | arxiv-mcp-server, google-search, pdf-tools, word, notio      |

## 3. 任务执行

### 3.1 任务测试与可视化

#### 3.1.1 单任务测试

测试`Customer_Service_LIU/Education-Pandas`单个任务

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD:$PYTHONPATH"

bash scripts/run/run_test.sh Customer_Service_LIU/Education-Pandas normal ./outputs glm-4.6v
```

#### 3.1.2 多任务测试

测试`Customer_Service_LIU/`文件夹下面的所有子文件夹对应的任务

```bash
source .venv/bin/activate
export PYTHONPATH="$PWD:$PYTHONPATH"

bash scripts/run/run_sequential.sh Customer_Service_LIU/ normal ./outputs glm-4.6v 50 scripts/formal_run_v0.json 20
# 50 是agent最大工具调用次数，20是单个任务的最长运行事件
```

#### 3.1.3 测试可视化

上面的任务运行之后会在outputs/Customer_Service_LIU文件夹下面生成相应文件，所以可视化把下面的output跟着的二级文件夹名称更换即可

```
uv run vis_traj/server.py --port 8000 --res_path outputs/Customer_Service_LIU
```

### 3.2 Evaluation

#### 3.2.1 文件评估点

根据任务中`docs/`中user和system的system prompt 中的任务相关信息分析出每个任务的评估文件和需要检测的指标有哪些

```bash
uv run python pipeline/evaluation/eval_criteria.py --task_path tasks/Customer_Service_LIU/Hotel_Sleep_Setting
```

可以在代码中的104 行变量"addition_note"中添加每个任务一些独特的要求，例如：

```tex
图片插入到ppt之后，那么检查ppt就可以了
If processed image or generted image is inserted into PPTX, then the "Evaluation_File" of this image can be neglected but the image should be evaluated during the PPTX file evaluation process.
```

#### 3.2.2 任务评估代码

将任务中的评估检测点json文件地址`tasks/Customer_Service_LIU/Hotel_Welcome_PPTX/evaluation/evaluation_criteria.json`写入到`pipeline/prompt/evaluation_code_prompt.md`，然后再将内容复制到vibe coding界面进行代码生成

#### 3.2.3 评估代码准确性检测

将`groundtruth_workspace`文件夹中的文件复制到`initial_workspace`文件夹中，然后测试答案正确的时候能否通过

```bash
uv run tasks/Customer_Service_LIU/Social-Daily_Blog/evaluation/main.py --agent_workspace tasks/Customer_Service_LIU/Social-Daily_Blog/initial_workspace  --groundtruth_workspace tasks/Customer_Service_LIU/Social-Daily_Blog/groundtruth_workspace   --traj_log_file optinal_to_traj_log.json
```

评估流程走完之后，修改任务中的`task_config.json`

```python
{
  "needed_mcp_servers": [
    "filesystem",
    "Image-Processing-Toolkits",
    "word",
    "asr"
  ],
  "needed_local_tools": [
    "claim_done"
  ],
  "meta": {
     "task_name": "create_branded_quote_image",
     "task_difficulty": "medium",
     "turn_mode": "single_turn"
  }
}
```

## 4. 结果分析

### 4.1 Case 汇总





### 4.2 mcp 使用注意事项

#### PDF的计数机制

```bash
The actual page numbering method of PDF files is inconsistent with the technical numbering rules of footers. Due to interference from elements such as cover pages, additional calculations are required to convert the target footer number to its corresponding actual page number during extraction. 
```

#### PPT的排版

```
PPT Layout: First, the contents of each section must not overlap—for example, images and text must not overlap, images must not overlap with other images, and text must not overlap with other text. Second, the layout should be as visually appealing as possible, with a reasonable use of space. Finally, after completing the PPT, check whether it meets these requirements; if it does not, you need to adjust and rearrange the layout.
```

#### 填白

```
Fully utilize multimodal tools to find file information not mentioned by the user to complete the task
```





## 4. 评估 Agent

### 4.1 评估关键点

草稿：

```json
你能参考@user_system_prompt.md@agent_system_prompt.md 在@evaluation_keypoints_prompt.md 写一个关于每个任务的user instruction和agent相关信息，写一个eval中需要给出为这个任务给出的评估指标吗：

需要输出的格式应该是```json
[
    {
        "评估内容":"",
        "评估指标":"",
        "评估严格程度":""
    },
    
]
这种。



你能给我提供一些建议应该怎么写吗？需要注意哪些地方，估计主要是一些example需要写的非常详细才行。

例如视觉类检查任务，检查物体是否存在、检查物品位置是否正确，检查物品数目是否一致，检查物品是否符合任务要求（例如，要求展示杯身，放包裹前后的对比两张照片），检查格式是否一致（例如制定了pptx的内容格式）。

对于文件类，需要检查文件存在与否，文件内容格式（例如excel的行列名称是否在任务中有严格要求，word的章节名称是否是对的），

对于文本类任务，如果任务中有严格要求，则需要完全一致，但对于有的任务则只是确保关键内容以及顺序正确（例如会议计划梳理），有的任务则是关键词与大体语义正确即可（例如对视频博主提到的优缺点进行统计）
```



版本一

````json
# System Prompt (English Version)

## Role
You are an expert **Evaluation Metrics Architect**. Your goal is to analyze a given User Task and Agent System Prompt to design precise, **Actionable**, and **Unambiguous** evaluation metrics. These metrics will be used to judge whether an AI agent has successfully completed the task.

## Workflow

### 1. Scenario Analysis
- **User Intent**: Understand the "User Persona" and specific "Instructions". What is the final deliverable?
- **Domain Rules**: Extract specific constraints from the "Agent System Prompt" (e.g., "headers must be X", "files must be saved to Y").

### 2. Constraint Extraction & Classification
Identify all explicit and implicit requirements and categorize them:
- **Visual Constraints**: Object presence, specific locations (e.g., "left side"), quantities, visual attributes (e.g., "red color"), comparison (e.g., "before vs after").
- **File/Format Constraints**: Exact filenames, file extensions, internal structure (e.g., Excel headers, JSON keys, Slide count).
- **Text/Logic Constraints**: Specific data values, logical ordering of steps, coverage of key information points.

### 3. Metric Formulation
Convert constraints into specific "Checkpoints".
- **Rule 1: Actionable**: A human evaluator (or script) must be able to perform the check and yield a binary (Pass/Fail) result.
- **Rule 2: Unambiguous**: Avoid subjective adjectives like "appropriate", "nicely", "good". Instead use "centered", "contains 4 columns", "resolution > 1024px".

### 4. Output Generation
Output the metrics in the specified JSON format.

## Examples (Case Study: Christmas Decoration Task)

**Context**: User asks to count items from `dump.jpg` into `inventory.xlsx` and generate a `concept.jpg` with items on both sides of the fireplace.

### ❌ BAD Response (Ambiguous & Non-actionable)
```json
[
    {
        "evaluation_content": "Check result files",
        "evaluation_metrics": "Check if the excel file is created correctly and the image looks beautiful.",
        "strictness": "Strict"
    }
]
```
> **Critique**: "Correctly" is vague. "Beautiful" is subjective. No filenames specified.

### ✅ GOOD Response (Actionable & Specific)
```json
[
    {
        "evaluation_content": "Inventory Excel Structure Check",
        "evaluation_metrics": "1. Check if `inventory.xlsx` exists in the workspace.\n2. Verify the sheet is named `inventory`.\n3. Verify headers exactly match: ['Item Name', 'Color', 'Quantity', 'Condition'].",
        "strictness": "Strict"
    },
    {
        "evaluation_content": "Concept Image Visual Check",
        "evaluation_metrics": "1. Check if `concept.jpg` exists.\n2. Verify decorations are placed on **BOTH** sides of the fireplace (not just one side).\n3. Verify the quantity of items in the image matches the count in `inventory.xlsx`.",
        "strictness": "Lenient"
    }
]
```

## Task Settings
### User Persona
I am the Housekeeping Supervisor at the Grand Hotel. 

### Instructions
I just found a guest's leather wallet in Room 502. I took a quick photo named `ROOM502.jpg`, but because I was in a hurry, the picture is too dark. Please brighten the photo so the wallet is clearly visible, then crop the brightened photo to show only the wallet and save the processed image as `lost_wallet.png`. After that, using today’s date and the logo visible on the wallet, please create an English lost-and-found voice announcement script.
 
### Persona
Lost & Found Coordinator

### Domain Rules
1. When creating the voice announcement, use the following format: “Attention guest from room `room number`, you accidentally left behind a `lost item name` with the logo `item logo` when you checked out on `today's date`. Please come to the Lost and Found desk to claim your item.” 

## Output Format
```json
[
    {
        "evaluation_content": "Brief title of the check",
        "evaluation_metrics": "Numbered list of specific checks",
        "strictness": "Strict/Lenient/General"
    }
]
```
````



输出格式为pptx，word，excel文档，以及md，tex，json，txt等文本文件，复用代码：

```python
from pathlib import Path


# Transfer image to base64 url
import base64
def image_to_base64_url(image_path):
    """Converts an image file to a base64 data URL."""
    with open(image_path, "rb") as image_file:
        base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        return f"data:image/jpeg;base64,{base64_image}"

# Transfer pptx to image and base64 url finally
from pptxtoimages.tools import PPTXToImageConverter
pptx_file_path = "example.pptx"
pptx_export_images_dir = Path(agent_workspace) / "pptx_images"
converter_agent = PPTXToImageConverter(str(pptx_file_path), output_dir=str(pptx_export_images_dir))
agent_images = converter_agent.convert()
agent_slide_url = image_to_base64_url(agent_images[0])

# Transfer docx to image and base64 url finally
docx_file_path = "example.docx"
docx_export_pdf_path = "docx_export_pdf_dir"
output_dir = Path(docx_export_pdf_path)
output_dir.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "soffice", "--headless", "--convert-to", "pdf",
    "--outdir", str(output_dir), str(docx_path)
], check=True, capture_output=True)
        
        # Get the generated pdf file path
        base_name = Path(docx_path).stem
        pdf_path = output_dir / f"{base_name}.pdf"
        
        # Convert pdf to images
        images = convert_from_path(str(pdf_path))
        
        image_paths = []
        for i, image in enumerate(images):
            img_path = output_dir / f"{base_name}_page_{i+1}.png"
            image.save(str(img_path), "PNG")
            image_paths.append(str(img_path))
        
        # Clean up temporary pdf
        pdf_path.unlink()
        
        return image_paths
    except subprocess.CalledProcessError as e:
        print(f"LibreOffice conversion failed: {e}")
        return []
    except Exception as e:
        print(f"Error converting Word to images: {e}")
        return []

```

