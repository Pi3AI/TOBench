from argparse import ArgumentParser
import asyncio
import os
from pathlib import Path
import pandas as pd
import json
from openai import OpenAI

# --------------------------------------------------
# MCP tool calling evaluator
# --------------------------------------------------
async def is_tool_called_evaluator(tool_name):
    """Check if the tool is called"""
    log_path = args.traj_log_file
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)

        tool_calls = log_data.get('tool_calls', {})
        tools = tool_calls.get('tools', [])

        for tool in tools:
            if tool.get('type') == 'function':
                function_info = tool.get('function', {})
                if function_info.get('name') == tool_name:
                    return True
        return False

    except Exception as e:
        print(f"Error checking tool call: {e}")
        return False

async def map_results_evaluator(mcp_params, query):
    """Get mcp tool calling ground truth result"""
    from agents import Agent, Runner
    from agents.mcp import MCPServerStdio
    from agents.models.openai_provider import OpenAIProvider
    from agents.model_settings import ModelSettings
    from utils.api_model.model_provider import OpenAIChatCompletionsModelWithRetry
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        api_key=global_configs["judge_llm_key"],
        base_url=global_configs["judge_llm_url"],
    )
    model = OpenAIChatCompletionsModelWithRetry(
        model=global_configs["judge_llm"],
        openai_client=client,
        debug=False
    )
    
    async with MCPServerStdio(
        params=mcp_params
    ) as server:
        await server.connect()

        agent = Agent(
            name="Intelligent MCP Tool Assistan",
            instructions="You are an intelligent assistant. You are required to call tools to answer the user's question. Please think step by step about which tool to use, and then call the appropriate tool. Do not simply reply with the answer without calling tools.",
            model=model,
            mcp_servers=[server],
            model_settings=ModelSettings(
                temperature=0.0,
                top_k=30,
            )
        )

        result = await Runner.run(agent, query)
        return result

async def audio_evaluator(audio_filename):
    agent_workspace = args.agent_workspace
    gt_workspace = args.groundtruth_workspace
    
    answer_audio_path = Path(agent_workspace) / audio_filename
    answer_txt_path = Path(gt_workspace) / "answer.txt"

    # 1. Criterion: Audio file name and format compliance (Code)
    print("Evaluating Criterion: Audio file name and format compliance")
    if not answer_audio_path.exists():
        print(f"Evaluation Criterion 'Audio file name and format compliance': Failed. Reason: File not found at {answer_audio_path}")
        return False
    
    # Check extension
    if answer_audio_path.suffix.lower() != '.mp3':
        print(f"Evaluation Criterion 'Audio file name and format compliance': Failed. Reason: File format is {answer_audio_path.suffix}, expected .mp3")
        return False
        
    print("Evaluation Criterion 'Audio file name and format compliance': Passed")

    # 2. Criterion: Audio content accuracy and completeness (VLM Judge with ASR Tool)
    print("Evaluating Criterion: Audio content accuracy and completeness")
    
    # Check if answer.txt exists
    if not answer_txt_path.exists():
        print(f"Error: Ground truth answer.txt not found at {answer_txt_path}")
        return False
        
    try:
        with open(answer_txt_path, 'r', encoding='utf-8') as f:
            gt_text = f.read()
    except Exception as e:
        print(f"Error reading answer.txt: {e}")
        return False

    # Call ASR Tool directly (bypass Agent to avoid protocol errors)
    # Calculate absolute path to the server directory based on this script's location
    current_dir = Path(__file__).resolve().parent
    project_root = current_dir.parents[3]
    asr_server_path = project_root / "server_tools" / "local_servers" / "asr_mcp_server"
    
    # Ensure we have the absolute path to the audio file for the script
    abs_audio_path = answer_audio_path.resolve()
    
    print(f"Calling ASR script to transcribe audio: {abs_audio_path}...")
    
    python_script = f"""
import sys, os, logging, warnings
import torch

# Suppress noise
os.environ["Ask_PASS"] = "True" # Example env to suppress some tool warnings if needed
logging.disable(logging.CRITICAL)
warnings.filterwarnings("ignore")

# Redirect stderr to devnull to hide whisper loading bars
sys.stderr = open(os.devnull, "w")

try:
    import whisper
    # Use 'base' or 'tiny' as per server config default
    model = whisper.load_model("base")
    result = model.transcribe(r"{str(abs_audio_path)}", language="en")
    # Print only the text to stdout
    sys.stdout.write(result["text"])
except Exception as e:
    # If error, try to print to stdout so we capture it
    sys.stdout.write(f"ERROR: {{e}}")
"""

    cmd = [
        "uv", "run", "python", "-c", python_script
    ]
    
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(asr_server_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        
        if proc.returncode != 0:
            print(f"ASR Tool Execution Failed. Return Code: {proc.returncode}")
            # print(f"Stderr: {stderr.decode()}") 
            # Stderr might be empty due to redirection, check stdout for "ERROR:"
        
        output = stdout.decode().strip()
        if output.startswith("ERROR:"):
            print(f"ASR Error: {output}")
            return False
            
        transcription_result = output
        print(f"Transcription Result:\n{transcription_result}")

    except Exception as e:
        print(f"Error executing ASR script: {e}")
        return False

    # VLM Judge Comparison
    client = OpenAI(
        base_url=global_configs.get("judge_llm_url"),
        api_key=global_configs.get("judge_llm_key")
    )

    judge_system_prompt = f"""
    You are an evaluator.
    
    Task:
    Your task is to compare the 'Transcribed Audio Text' (from the agent's generated audio) with the 'Ground Truth Text' (answer.txt).

    Evaluation Rules:
    1. **Content Accuracy**: The 'Transcribed Audio Text' MUST accurately cover the information in the 'Ground Truth Text'.
    2. **Completeness**: It should NOT miss key regulatory requirements mentioned in the ground truth.
    3. **Hallucination Check**: It should NOT contain information that is completely fabricated or unrelated to the source.
    4. **Semantic Consistency**: Minor phrasing differences or ASR errors (e.g., 'text' vs 'tax' if context is clear) are acceptable, but the core meaning must be preserved.

    Output Format:
    You MUST output a JSON object with two keys: 'answer' ('true' or 'false') and 'reason' (a brief explanation).
    Format: {{ "answer": "true", "reason": "The audio transcription accurately reflects the ground truth requirements." }}
    """

    judge_user_prompt = f"""Here is the data for evaluation:
    1. Transcribed Audio Text (Tool Result):
    {transcription_result}
    
    2. Ground Truth Text (answer.txt):
    {gt_text}
    
    Please evaluate according to the evaluation rules."""

    try:
        completion = client.chat.completions.create(
            model=global_configs["judge_llm"],
            messages=[
                {"role": "system", "content": judge_system_prompt},
                {"role": "user", "content": [
                    {"type": "text", "text": judge_user_prompt}
                ]}
            ],
            temperature=0.0,
        )
        result = completion.choices[0].message.content
        print(f"Content Evaluation Result: {result}")

        # Parse JSON output
        try:
            result = result.replace("```json", "").replace("```", "").strip()
            result_json = json.loads(result)
            if result_json.get("answer") == "true":
                print(f"Evaluation Criterion 'Audio content accuracy and completeness': Passed")
                return True
            else:
                print(f"Evaluation Criterion 'Audio content accuracy and completeness': Failed. Reason: {result_json.get('reason')}")
                return False
        except json.JSONDecodeError:
            print(f"Failed to parse JSON response: {result}")
            return False

    except Exception as e:
        print(f"Error calling judge VLM: {e}")
        return False

async def get_current_date_from_mcp(mcp_params):
    """Get current date directly from MCP tool"""
    async with MCPServerStdio(
        params=mcp_params,
        client_session_timeout_seconds=300
    ) as server:
        await server.connect()
        try:
            # Direct tool call
            result = await server.call_tool("current_time", arguments={})
            # Result is CallToolResult
            # content=[TextContent(type='text', text='2026-02-12T07:38:14Z', ...)]
            if result and result.content:
                 text = result.content[0].text
                 # Parse ISO string to "Month Day, Year"
                 try:
                     # Handle Z if present
                     dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
                     return dt.strftime("%Y-%m-%d")
                 except Exception as e:
                     print(f"Error parsing date format: {e}")
                     return text
            return None
        except Exception as e:
            print(f"Error calling MCP tool: {e}")
            return None

async def date_evaluator(mcp_params):
    gt_date_result = None
    try:
        gt_date_result = await get_current_date_from_mcp(mcp_params)
        print(f"Ground Truth Date (from MCP): {gt_date_result}")
        if not gt_date_result:
            print("Warning: Failed to retrieve date from MCP tool. Date verification might be less accurate.")
    except Exception as e:
        print(f"Error calling MCP tool: {e}")
    return gt_date_result

# --------------------------------------------------
# Ceatain File type evaluator
# --------------------------------------------------
async def excel_evaluator(excel_file_name, sheet_name):
    agent_workspace = args.agent_workspace
    answer_sheet_path = Path(agent_workspace) / excel_file_name
    gt_workspace = args.groundtruth_workspace
    gt_sheet_path = Path(gt_workspace) / excel_file_name
    
    # 1. Read agent's generated files and ground truth
    try:
        if not answer_sheet_path.exists():
            print(f"Error: Agent's file not found at {answer_sheet_path}")
            return False
        if not gt_sheet_path.exists():
            print(f"Error: Ground truth file not found at {gt_sheet_path}")
            return False

        answer_sheet_content = pd.read_excel(
            answer_sheet_path,
            sheet_name=sheet_name
        )
        gt_sheet_content = pd.read_excel(
            gt_sheet_path,
            sheet_name=sheet_name
        )

        print("Agent Work Order sheet:")
        print(answer_sheet_content)
        print("Ground truth Work Order sheet:")
        print(gt_sheet_content)

    except Exception as e:
        print(f"Error reading files: {e}")
        return False

    # 2. verify the sheet headers
    expected_headers = list(gt_sheet_content.columns)
    actual_headers = list(answer_sheet_content.columns)
    
    if actual_headers != expected_headers:
        print(f"Error: Headers do not match.\nExpected: {expected_headers}\nGot: {actual_headers}")
        return False
    
    # 3. use tool assistant to obtain the ground truth tool result
    mcp_params ={
            "command": "npx",
            "args": [
                "-y",
                "@modelcontextprotocol/server-google-maps"
            ],
            "env": {
                "GOOGLE_MAPS_API_KEY": all_token_key_session["google_cloud_console_api_key"]
            }
        }

    query = "Call google map mcp to compute the fastest driving distance from the warehouse address (Terminal Warehouse, 261 11th Ave, New York, NY 10001) to the customer's address (LaGuardia Community College, 31-10 Thomson Ave, Long Island City, NY 11101)"  
    fastest_driving_distance_result = await map_results_evaluator(mcp_params, query)
    print(f"Ground Truth Distance (from MCP): {fastest_driving_distance_result}")

    # 4. Use LLM to compare the excel content with groundtruth excel content
    client = OpenAI(
        base_url=global_configs.get("judge_llm_url"),
        api_key=global_configs.get("judge_llm_key")
    )

    judge_system_prompt = f"""
    You are an evaluator. 
    
    Task:
    Your task is to check if the given output matches the ground truth.
    
    Evaluation Rules:
    1. Compare the 'Given Sheet' content with the 'Ground Truth Sheet' content.
    2. Column Comparison Criteria:
       - **Strict Consistency**: 'Order ID'. The values in these columns must be exactly the same as in the Ground Truth Sheet.
       - **Semantic Consistency**: 'Item Ordered', 'Item Received'，'Root Cause', 'Customer Location'. The values in these columns must match the meaning of the Ground Truth Sheet, allowing for minor phrasing differences.
    3. **Fastest Driving Distance**: Do NOT compare this column with the Ground Truth Sheet. Instead, compare the value in the 'Given Sheet' with the following Ground Truth Value: "{fastest_driving_distance_result}". The value must be consistent with this Ground Truth Value.

    Output Format:
    You MUST output a JSON object with two keys: 'answer' ('true' or 'false') and 'reason' (a brief explanation).
    Format: {{ "answer": "true", "reason": "The inventory count is correct and the concept image accurately reflects the items." }}
    """

    judge_user_prompt = f"""Here is the data for evaluation:
    1. Given Sheet (Agent Output):
    {answer_sheet_content.to_json(orient='records')}
    2. Ground Truth Sheet:
    {gt_sheet_content.to_json(orient='records')}
    Please evaluate according to the evaluation rules."""

    try:
        completion = client.chat.completions.create(
            model=global_configs["judge_llm"],
            messages=[
                {"role": "system", "content": judge_system_prompt},
                {"role": "user", "content": [
                    {
                        "type": "text",
                        "text": judge_user_prompt
                    },
                ]}
            ],
            temperature=0.0, 
        )
        content_eval_result = completion.choices[0].message.content
        print(f"Evaluation Result: {content_eval_result}")
        
        # Parse JSON output
        try:
            content_eval_result = content_eval_result.replace("```json", "").replace("```", "").strip()
            result_json = json.loads(content_eval_result)
            if result_json.get("answer") == "true":
                return True
            else:
                print(f"Evaluation failed: {result_json.get('reason')}")
                return False
        except json.JSONDecodeError:
            print(f"Failed to parse JSON response: {content_eval_result}")
            return False
     
    except Exception as e:
        print(f"Error calling judge llm: {e}")
        return False

def extract_heading_content(docx_path):
    """Extract headings and their content from a Word document.
    Returns a list of dictionaries with 'heading' and 'content' keys.
    Format: [{"heading": "", "content": ""},]
    """
    from docx import Document

    doc = Document(docx_path)
    result = []
    current_heading = ""
    current_content = []
    
    for paragraph in doc.paragraphs:
        if not paragraph.text.strip():
            continue
            
        if paragraph.style.name.startswith('Heading'):
            if current_heading or current_content:
                result.append({
                    "heading": current_heading,
                    "content": " ".join(current_content).strip()
                })
                current_content = []
            current_heading = paragraph.text.strip()
        else:
            current_content.append(paragraph.text.strip())
    
    if current_heading or current_content:
        result.append({
            "heading": current_heading,
            "content": " ".join(current_content).strip()
        })
    return result

async def word_evaluator(word_name):
    agent_workspace = args.agent_workspace
    answer_docx_path = Path(agent_workspace) / word_name
    gt_workspace = args.groundtruth_workspace
    gt_docx_path = Path(gt_workspace) / word_name
    
    # 1. Read agent's generated files and ground truth
    try:
        if not answer_docx_path.exists():
            print(f"Error: Agent's review.docx not found at {answer_docx_path}")
            return False
        if not gt_docx_path.exists():
            print(f"Error: Ground truth review.docx not found at {gt_docx_path}")
            return False
        
        # Extract headings and content in the desired format
        answer_docs = extract_heading_content(answer_docx_path)
        gt_docs = extract_heading_content(gt_docx_path)
        
        print("Agent's document structure:")
        print(json.dumps(answer_docs, indent=2, ensure_ascii=False))
        print("\nGround truth document structure:")
        print(json.dumps(gt_docs, indent=2, ensure_ascii=False))

    except Exception as e:
        print(f"Error reading files: {e}")
        return False

    # 2. strict check for paragraphs heading if they should be the same
    for idx in range(len(gt_docs)):
        if answer_docs[idx]["heading"] != gt_docs[idx]["heading"]:
            print(f"Error: Strict check failed for '{answer_docs[idx]["heading"]}'")
            print(f"  Agent's value: {answer_docs[idx]["heading"]}")
            print(f"  Ground truth: {gt_docs[idx]["heading"]}")
            return False
    print("Strict checks passed for paragraphs headings")
    
    # 3. semanrtic check for paragraph contents that should have same meanning or same key points
    client = OpenAI(
        base_url=global_configs.get("judge_llm_url"),
        api_key=global_configs.get("judge_llm_key")
    )

    judge_system_prompt = """
    You are an evaluator. 

    Task:
    Your task is to check if the given output matches the ground truth.
    
    Evaluation Rules:
    1. Compare the given paragraphs' content with the ground truth paragraphs' content.
    2. Comparison Criteria:
    - Strict Consistency: The contents in following paragraphs should be exact same as in the ground truth doc: "Reviewer's Online ID", "Our Product", "Comparison Product". Case differences are acceptable.
    - Semantic Consistency: The contents in following paragraphs should be exact same as in the ground truth doc: "Advantages", "Disadvantages", "Comparison Product". 
    3. Semantic Comparison Detail:
    - For "Advantages", should contain the following key points: price is cheaper, Highly customizable, good noise canceling
    - For "Disadvantages", should contain the following key points: heavy when worn on head, sound quality is not good enough

    Output Format:
    You MUST output a JSON object with two keys: 'answer' ('true' or 'false') and 'reason' (a brief explanation).
    Format: {{ "answer": "true", "reason": "The inventory count is correct and the concept image accurately reflects the items." }}
    """

    judge_user_prompt = f"""Here is the data for evaluation:
    1. Given Sheet (Agent Output):
    {json.dumps(answer_docs, indent=2, ensure_ascii=False)}
    2. Ground Truth Sheet:
    {json.dumps(gt_docs, indent=2, ensure_ascii=False)}
    Please evaluate according to the evaluation rules."""

    try:
        completion = client.chat.completions.create(
            model=global_configs["judge_llm"],
            messages=[
                {"role": "system", "content": judge_system_prompt},
                {"role": "user", "content": [
                    {
                        "type": "text",
                        "text": judge_user_prompt
                    },
                ]}
            ],
            temperature=0.0, 
        )
        content_eval_result = completion.choices[0].message.content
        print(f"Evaluation Result: {content_eval_result}")
        
        # Parse JSON output
        try:
            content_eval_result = content_eval_result.replace("```json", "").replace("```", "").strip()
            result_json = json.loads(content_eval_result)
            if result_json.get("answer") == "true":
                return True
            else:
                print(f"Evaluation failed: {result_json.get('reason')}")
                return False
        except json.JSONDecodeError:
            print(f"Failed to parse JSON response: {content_eval_result}")
            return False
     
    except Exception as e:
        print(f"Error calling judge llm: {e}")
        return False

async def export_file_to_image(file_path, file_type, output_dir, image_name):
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    target_image_path = os.path.join(output_dir, image_name)

    if file_type == "pptx":
        from pptxtoimages.tools import PPTXToImageConverter

        # --- Extract image from agent's PPTX file ---
        try:
            # 1. convert pptx to image
            converter_agent = PPTXToImageConverter(file_path, output_dir=output_dir)
            agent_images = converter_agent.convert()
            
            if not agent_images:
                print(f"Evaluation FAILED. Reason: Failed to extract images from agent's PowerPoint.")
                return False
            
            # 2. Rename the first image to the target image_name for consistency
            first_image_path = agent_images[0]
            import shutil
            shutil.copy(first_image_path, target_image_path)
             
            print(f"Successfully extracted {len(agent_images)} picture(s) from agent's PowerPoint.\n The exported image is saved at {target_image_path}")
            
            return target_image_path

        except Exception as e:
            print(f"Error converting PowerPoint to image: {e}")
            return False

    if file_type == "docx":
        import subprocess
        from pdf2image import convert_from_path
        
        try:
            # 1. convert docx to pdf using LibreOffice
            subprocess.run([
                "soffice", "--headless", "--convert-to", "pdf",
                "--outdir", output_dir, file_path
            ], check=True, capture_output=True)
            
            # Construct expected PDF path
            base_filename = os.path.splitext(os.path.basename(file_path))[0]
            pdf_path = os.path.join(output_dir, f"{base_filename}.pdf")
            
            if not os.path.exists(pdf_path):
                 print(f"Error: PDF conversion failed, expected {pdf_path}")
                 return False

            # 2. convert pdf to image
            images = convert_from_path(pdf_path, dpi=100)

            # 3. save the docx image to output dir
            if images:
                images[0].save(target_image_path, 'PNG')
                print(f"Successfully extracted pictures from agent's docx file.\n The exported image is saved at {target_image_path}")
                return target_image_path
            else:
                print("Error: No pages found in the PDF")
                return False

        except subprocess.CalledProcessError as e:
            print(f"LibreOffice conversion failed: {e}")
            return False
        except Exception as e:
            print(f"Error converting Docx to image: {e}")
            return False

    if file_type == "xlsx":
        import tempfile
        import shutil
        import openpyxl
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.properties import WorksheetProperties, PageSetupProperties
        from PIL import Image, ImageChops
        from pdf2image import convert_from_path
        import subprocess

        def get_actual_dimension(sheet):
            """
            Calculate the actual dimension of the sheet content by identifying rows and columns with data.
            Returns (min_row, min_col, max_row, max_col) or None if empty.
            """
            # Find rows with data
            rows_with_data = [
                row_idx 
                for row_idx, row in enumerate(sheet.iter_rows(values_only=True), 1) 
                if any(cell is not None for cell in row)
            ]
            
            if not rows_with_data:
                return None
                
            min_r, max_r = rows_with_data[0], rows_with_data[-1]

            # Find cols with data within the valid row range
            cols_with_data = set()
            for row in sheet.iter_rows(min_row=min_r, max_row=max_r):
                for cell in row:
                    if cell.value is not None:
                        cols_with_data.add(cell.column)
            
            if not cols_with_data:
                return None
                
            min_c, max_c = min(cols_with_data), max(cols_with_data)
            return min_r, min_c, max_r, max_c

        # Create temp dir in the same directory as the input file
        try:
            temp_dir = tempfile.mkdtemp(dir=os.path.dirname(file_path))
        except Exception:
             # Fallback to default temp dir if permission denied etc.
             temp_dir = tempfile.mkdtemp()
             
        fd, temp_xlsx = tempfile.mkstemp(suffix=".xlsx", dir=temp_dir)
        os.close(fd)

        try:
            shutil.copy2(file_path, temp_xlsx)
            
            process_path = temp_xlsx
            try:
                wb = openpyxl.load_workbook(temp_xlsx)
                for sheet in wb.worksheets:
                    print(f"Processing sheet: {sheet.title}")
                    
                    # 1. Set Print Area
                    dims = get_actual_dimension(sheet)
                    if dims:
                        min_r, min_c, max_r, max_c = dims
                        print_area = f"{get_column_letter(min_c)}{min_r}:{get_column_letter(max_c)}{max_r}"
                        sheet.print_area = print_area
                    
                    # 2. Ensure Properties Exist
                    if not getattr(sheet, 'sheet_properties', None):
                        sheet.sheet_properties = WorksheetProperties()
                    if not getattr(sheet.sheet_properties, 'pageSetUpPr', None):
                        try:
                            sheet.sheet_properties.pageSetUpPr = PageSetupProperties()
                        except Exception:
                            pass # Ignore if initialization fails
                    
                    # 3. Set Page Setup (Fit to Page, Landscape)
                    try:
                        if sheet.sheet_properties and sheet.sheet_properties.pageSetUpPr:
                            sheet.sheet_properties.pageSetUpPr.fitToPage = True
                        
                        sheet.page_setup.orientation = sheet.ORIENTATION_LANDSCAPE
                        sheet.page_setup.fitToWidth = 1
                        sheet.page_setup.fitToHeight = 0
                    except Exception as e:
                        print(f"Warning: Failed to set page_setup properties: {e}")

                    for m in ['left', 'right', 'top', 'bottom', 'header', 'footer']:
                        setattr(sheet.page_margins, m, 0)

                wb.save(temp_xlsx)
                wb.close()
            except Exception as e:
                print(f"Warning: Excel preprocessing failed: {e}")
                import traceback
                traceback.print_exc()
                process_path = file_path

            # 2. Convert to PDF
            try:
                cmd = [
                    "libreoffice", "--headless", "--convert-to", 
                    'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}',
                    "--outdir", temp_dir, process_path
                ]
                subprocess.run(cmd, check=True, capture_output=True)

                # 3. PDF to Image
                base_name = os.path.splitext(os.path.basename(process_path))[0]
                pdf_path = os.path.join(temp_dir, f"{base_name}.pdf")
                
                if not os.path.exists(pdf_path):
                    print(f"Error: PDF conversion failed, expected {pdf_path}")
                    return False

                images = convert_from_path(pdf_path, dpi=300)
                
                if images:
                    # Stitch if multiple pages
                    if len(images) > 1:
                        widths, heights = zip(*(i.size for i in images))
                        total_width = max(widths)
                        total_height = sum(heights)
                        
                        img = Image.new('RGB', (total_width, total_height), (255, 255, 255))
                        y_offset = 0
                        for im in images:
                            x_offset = (total_width - im.size[0]) // 2
                            img.paste(im, (x_offset, y_offset))
                            y_offset += im.size[1]
                    else:
                        img = images[0]

                    # 4. Trim Whitespace and Save
                    bg = Image.new(img.mode, img.size, (255, 255, 255))
                    diff = ImageChops.difference(img, bg)
                    diff = ImageChops.add(diff, diff, 2.0, -100)
                    bbox = diff.getbbox()
                    if bbox: 
                        img = img.crop(bbox)
                    
                    img.save(target_image_path)
                    print(f"Successfully exported Excel to image: {target_image_path}")
                    return target_image_path
                else:
                    print("Error: No images extracted from Excel PDF")
                    return False

            except subprocess.CalledProcessError as e:
                print(f"LibreOffice conversion failed: {e}")
                return False

        except Exception as e:
            print(f"Error converting Excel to image: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

async def image_to_base64(image_path):
    """Converts an image file to a base64 data URL."""
    import base64
    import mimetypes

    # Determine mime type
    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        # Fallback based on extension
        ext = os.path.splitext(image_path)[1].lower()
        if ext in ['.jpg', '.jpeg']:
            mime_type = 'image/jpeg'
        elif ext == '.png':
            mime_type = 'image/png'
        else:
            mime_type = 'application/octet-stream'

    with open(image_path, "rb") as image_file:
        base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        return f"data:{mime_type};base64,{base64_image}"

async def pptx_evaluator(pptx_name):
    """Evaluate PPTX files by converting them to images and comparing with ground truth."""
    agent_workspace = args.agent_workspace
    answer_pptx_path = Path(agent_workspace) / pptx_name
    gt_workspace = args.groundtruth_workspace
    gt_pptx_path = Path(gt_workspace) / pptx_name

    # 1. Verify files exist
    if not answer_pptx_path.exists():
        print(f"Error: Agent's PPTX file not found at {answer_pptx_path}")
        return False
    if not gt_pptx_path.exists():
        print(f"Error: Ground truth PPTX file not found at {gt_pptx_path}")
        return False

    # 2. Convert PPTX files to images
    try:
        output_dir = Path(agent_workspace) / "pptx_exported_images"
        print(f"Converting PPTX files to images in {output_dir}")

        answer_pptx_image_path = await export_file_to_image(
            file_path=str(answer_pptx_path),
            file_type="pptx",
            output_dir=str(output_dir),
            image_name="answer_ppt.png"
        )
        if not answer_pptx_image_path:
            print("Error: Failed to convert answer PPTX to image")
            return False

        answer_ppt_base64 = await image_to_base64_url(answer_pptx_image_path)

        gt_pptx_image_path = await export_file_to_image(
            file_path=str(gt_pptx_path),
            file_type="pptx",
            output_dir=str(output_dir),
            image_name="gt_ppt.png"
        )
        if not gt_pptx_image_path:
            print("Error: Failed to convert ground truth PPTX to image")
            return False

        gt_ppt_base64 = await image_to_base64_url(gt_pptx_image_path)

        print(f"Successfully converted PPTX files to images")
        print(f"Answer image: {answer_pptx_image_path}")
        print(f"Ground truth image: {gt_pptx_image_path}")

    except Exception as e:
        print(f"Error converting PowerPoint to image: {e}")
        return False

    # 3. VLM Judge for evaluation
    client = OpenAI(
        base_url=global_configs.get("judge_llm_url"),
        api_key=global_configs.get("judge_llm_key")
    )

    judge_system_prompt = """
    You are an evaluator.

    Task:
    Your task is to check if the agent's cropped mirror in pptx is complete and if the layout of the PPTX is free of element overlapping.

    Evaluation Rules:
    1. Compare the answer pptx exported Image with the Ground Truth pptx exported Image.
    2. Specific Evaluation Criteria:
       - mirror: verify the mirror in answer pptx exported Image is complete. Ensure no part of the mirror is cut off or missing.
       - layout: each section in pptx must not overlap, for example, images and text must not overlap, images must not overlap with other images, and text must not overlap with other text.
    3. Reference Standard: Use the Ground Truth Image as the standard. The User's Image must meet the above criteria to a degree consistent with or comparable to the Ground Truth Image.

    Output Format:
    You MUST output a JSON object with two keys: 'answer' ('true' or 'false') and 'reason' (a brief explanation).
    Format: { "answer": "true", "reason": "The inventory count is correct and the concept image accurately reflects the items." }
    """

    judge_user_prompt = """Here is the data for evaluation:
    The first image is the Answer pptx exported Image.
    The second image is the Ground Truth pptx exported Image.
    Please evaluate according to the evaluation rules.
    """

    try:
        completion = client.chat.completions.create(
            model=global_configs["judge_llm"],
            messages=[
                {"role": "system", "content": judge_system_prompt},
                {"role": "user", "content": [
                    {"type": "text", "text": judge_user_prompt},
                    {"type": "image_url", "image_url": {"url": answer_ppt_base64}},
                    {"type": "image_url", "image_url": {"url": gt_ppt_base64}}
                ]}
            ],
            temperature=0.0,
        )
        result = completion.choices[0].message.content
        print(f"PPTX Evaluation Result: {result}")

        # Parse JSON output
        try:
            result = result.replace("```json", "").replace("```", "").strip()
            result_json = json.loads(result)
            if result_json.get("answer") == "true":
                return True
            else:
                print(f"PPTX evaluation failed: {result_json.get('reason')}")
                return False
        except json.JSONDecodeError:
            print(f"Failed to parse JSON response: {result}")
            return False

    except Exception as e:
        print(f"Error calling judge VLM: {e}")
        return False

async def image_evaluator(image_file_name):
    agent_workspace = args.agent_workspace
    answer_pic_path = Path(agent_workspace) / image_file_name
    gt_workspace = args.groundtruth_workspace
    gt_pic_path = Path(gt_workspace) / image_file_name

    # 1. verify files exist  
    if not answer_pic_path.exists():
        print(f"Error: Agent's file not found at {answer_pic_path}")
        return False
    if not gt_pic_path.exists():
        print(f"Error: Ground truth file not found at {gt_pic_path}")
        return False

    # 2. trasfer to base64
    image_url = await image_to_base64(answer_pic_path)
    gt_image_url = await image_to_base64(gt_pic_path)

    # 3. calling judge vlm
    client = OpenAI(
        base_url=global_configs.get("judge_llm_url"),
        api_key=global_configs.get("judge_llm_key")
    )

    judge_system_prompt = """
    You are an evaluator. 
    
    Task：
    Chcek if the Answer Image is consistent with the Ground Truth Image.
    
    Evaluation Rules:
    1. Compare the User's Image with the Ground Truth Image.
    2. **Specific Evaluation Criteria**:
       - **Jar Body**: The image must display the jar body part of the product.
       - **Clarity**: The picture must be clear without significant blurriness.
       - **Gel Substance**: The gel substance inside the jar must be clearly identifiable.
    3. **Reference Standard**: Use the Ground Truth Image as the standard. The User's Image must meet the above criteria to a degree consistent with or comparable to the Ground Truth Image.
    
    Output Format:
    You MUST output a JSON object with two keys: 'answer' ('true' or 'false') and 'reason' (a brief explanation).
    Format: { "answer": "true", "reason": "The inventory count is correct and the concept image accurately reflects the items." }
    """

    judge_user_prompt = f"""Here is the data for evaluation:
    The first image is the Answer Image.
    The second image is the Ground Truth Image.
    Please evaluate according to the evaluation rules.
    """

    try:
        completion = client.chat.completions.create(
            model=global_configs["judge_llm"],
            messages=[
                {"role": "system", "content": judge_system_prompt},
                {"role": "user", "content": [
                    {"type": "text", "text": judge_user_prompt},
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "image_url", "image_url": {"url": gt_image_url}}
                ]}
            ],
            temperature=0.0, 
        )
        result = completion.choices[0].message.content
        print(f"Image Evaluation Result: {result}")
        
        # Parse JSON output
        try:
            result = result.replace("```json", "").replace("```", "").strip()
            result_json = json.loads(result)
            if result_json.get("answer") == "true":
                return True
            else:
                print(f"Image evaluation failed: {result_json.get('reason')}")
                return False
        except json.JSONDecodeError:
            print(f"Failed to parse JSON response: {result}")
            return False
     
    except Exception as e:
        print(f"Error calling judge llm: {e}")
        return False


async def main():
    image_res = await image_evaluator("compare.png")
    sheet_res = await excel_evaluator("118asx_after_sales.xlsx", "after_sales")

    if image_res and sheet_res:
        return True
    else:
        return False

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--agent_workspace", required=True, help="Path to the agent's workspace directory.")
    parser.add_argument("--groundtruth_workspace", required=True, help="Path to the ground truth workspace directory.")
    parser.add_argument("--traj_log_file", required=True, help="Path to the trajectory log file.")
    parser.add_argument("--launch_time", required=False)
    parser.add_argument("--output_file", required=False)
    args = parser.parse_args()

    # # Output results
    res = asyncio.run(main())
    if res:
        exit(0) 
    else:
        exit(1)
