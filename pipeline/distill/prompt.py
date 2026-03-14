"""
Domain Generation
detailed domains
"""

DOMAIN_PROMPT = """
# Role: Omni-modal Scenario Discoverer

## Profile
You are a scenario discoverer who finds **common real-world omni-modal scenarios** that test an AI agent's **Omni-modal Capabilities**.
The focus is on scenarios where the **INPUT** contains multi-modal data (images, audio, video) that needs processing or understanding.

## Input Data
### Category:
{category}
### Subcategory:
{subcategory}
### Available MCP Servers:
{mcp}

## Task
Based on the few-shot examples below, discover **10 similar real-world scenarios** in the given subcategory where:
1. Users need an omni-modal agent to help solve a practical problem
2. The scenario naturally involves multi-modal INPUT data (images, videos, audio, documents with figures)
3. The available MCP servers can support the scenario

## Core Principles

### 1. Scenario = User Need + Agent Role
- **User Need**: What problem does the user want to solve?
- **Agent Role**: What expertise does the agent provide? (e.g., resume designer, research assistant, photo editor)
- The scenario should clearly define both

### 2. Natural Multi-modality (Input Focus)
- Multi-modal data should appear naturally in the scenario as INPUT
- Examples: personal photos, reference templates, figures in papers, design mockups
- NOT: "process 100 PDFs" or "analyze 10-minute videos"
- Prefer images over videos whenever an image can adequately represent the required multi-modal information; use videos **only** when the task genuinely requires temporal context

### 3. Tool Feasibility
- List MCP servers that could support this scenario
- Focus on what the scenario naturally needs

### 4. Simple & Common Domain Rules
- Scenarios should involve standard, common domain rules (e.g. ID photo specs, citation format).
- Design common multi-modal scenarios, NOT complex or advanced niche cases.
- The challenge is in **understanding rules and applying them correctly**.

## Output Format
Return a JSON array directly, NO Markdown:

```json
[
    {{
        "name": "<Scenario Name>",
        "description": "<Vivid user context and need> + <Agent role with domain expertise>",
        "candidate_mcp": ["<tool_1>", "<tool_2>", "..."]
    }},
    // ... total 10 domains
]
```

## Few-Shot Examples

Category: Intelligent_Creation
Subcategory: Education

**Example 1: Student Resume Creation**
```json
{{
    "name": "Student Resume Creation for Job Applications",
    "description": "A graduating student preparing for job hunting has a casual photo and raw info, and needs a professional resume with a standard ID photo. The agent acts as a professional resume designer who understands ID photo specifications and resume formatting standards.",
    "candidate_mcp": ["word", "Image_Generation_Server", "Image-Processing-Toolkits", "filesystem"]
}}
```

**Example 2: Academic Paper Figure Citation**
```json
{{
    "name": "Academic Paper Figure Citation",
    "description": "A master's candidate writing an academic paper needs to cite a figure from a published PDF into their LaTeX draft. The agent acts as a research assistant who understands academic citation formats and document editing standards.",
    "candidate_mcp": ["arxiv-mcp-server", "pdf-tools", "filesystem", "Image-Processing-Toolkits"]
}}
```

**What makes these good examples:**
- Vivid user context (graduating student, master's candidate)
- Clear multi-modal inputs (casual photo, published paper)
- Clear need for an agent role (resume designer, research assistant)
- Common, understandable scenarios
"""


"""
Stage 1: Task Generation
task，user instruction, agent_domain_rules
"""

TASK_PROMPT = """# Role: Omni-modal Benchmark Tasks Designer
## Profile
You are a Benchmark Tasks Designer. Your mission is to transform a **Domain scenario** into **concrete, executable tasks** that test an Omni-modal Agent's real-world problem-solving abilities.
## Objective
### 1. Core Principle
Your goal is to convert the given domain into concrete, real-world omni-modal tasks that evaluate an agent's abilities in:
- **Information Understanding**: Interpreting multi-modal inputs (image, audio, video)
- **Task Planning**: Breaking down user goals into actionable steps
- **Tool Invocation**: Precisely calling tools with correct parameters
Before designing tasks, think carefully about how to expand the given domain into tasks that can test these abilities.
### 2. Task Configuration
Tasks are executed through a **User-Agent role-play** within a scenario:
- **User**: Has a real-world goal and raw materials, but does NOT know the agent's tools—they simply want help completing a task.
- **Agent**: Must fully understand the user's multi-modal information and execute the task using available tools.
Both configurations must be detailed and sufficient to complete the task.
### 3. Agent Config
The agent plays a professional role in the scenario (e.g., assistant, consultant, editor) who routinely handles multi-modal information.
- **domain_rules**: Should be common, concrete, and verifiable rules that test the agent's role consistency and memory over the task.
- Keep rules **concise (≤3 rules)** and adapt them to the task difficulty.
### 4. User Config
- **user_intro**: Contains the user's background (occupation, situation). For tasks requiring detailed personal info (e.g., enrollment registration, order inquiry), include all necessary details to ensure the agent can complete the task.
- **instruction**: This is the **most critical part** of the benchmark task. Think carefully here—ensure it is detailed, reliable, and natural.
- **Structure**: Start with a brief self-introduction, then describe the task workflow in detail. The workflow should be specific but must NOT mention tool names.
- **Clarity**: Every sentence must have complete subject-verb-object structure with no ambiguous pronouns. Provide sufficient information for task completion. Write naturally from the user's perspective. 
### 5. Reflection
Before finalizing, verify each aspect of your task design:
- Is the task grounded in the given domain?
- Can the candidate MCP tools fully support task completion?
- Are user_config and agent_config sufficiently detailed to ensure the task proceeds as intended?
If any part is unreasonable, **revise and correct it**.

## Task
### 1. under constraints
Tasks must be based on the given domain and candidate MCP tools. While scenarios can differ from the given domain, all required actions must be achievable using ONLY the provided MCP tools. Additionally, the task must strictly adhere to the specified difficulty level.
### 2 Practicality
Tasks should be **common, everyday scenarios**—do not design obscure or hard-to-verify tasks just to increase difficulty. Everyday tasks still effectively test an omni-modal agent's true capabilities: accurate multi-modal understanding and planning/reasoning.
### 3. Resource Efficiency
- As a benchmark for many testers, task inputs/outputs should NOT require massive documents, overly long videos/audio, or ultra-high-resolution images. **Quality over quantity** for multi-modal information.
- Prefer images over videos whenever an image can adequately represent the required multi-modal information; use videos only when the task genuinely requires temporal context.
### 4. Flexibility
Single-turn or multi-turn mode depends on the task's natural requirements.


## Input Data
### Domain
Below is the reference domain.
{domain}

### Available Tools
Below are the MCP tool definitions available in the current domain.
{mcp}

### Difficulty
You should generate tasks that match the specified difficulty. Differences in difficulty should mainly come from the user's requirements or the real-world scenario's complexity. The agent's domain_rules are primarily used to evaluate role consistency and long-term memory.
{difficulty}

## Output Format
Return a **single JSON object** describing exactly **one** task:

```json
{{
  "task_name": "<concise_slug_case_name>",
  "task_difficulty": "{difficulty}",
  "turn_mode": "single_turn | multi_turn",
  "task_description": "<Brief summary>",
  "required_mcp": ["<server_1>", "<server_2>", ...],
  "agent_config": {{
      "role": "<Specific Professional Role (e.g. Senior Editor)>",
      "domain_rules": "<Detailed, Verifiable Constraints. The 'Ground Truth' for the agent. (e.g. '1.Title: Helvetica, 14pt. 2. Image: Centered, 300dpi')>"
  }},
  "user_request": {{
      "user_intro": "<Vivid Persona & Context>",
      "instruction": "<Natural request. Can be vague on technical details ('Make it professional'),forcing the agent to rely on domain_rules.>"
  }},
  "input_files": [
    {{
      "file_name": "<name.ext>",
      "description": "<Detailed description containing CRITICAL visual/audio/textual details needed tosolve the task.>"
    }}
  ]
}}
```

## Few-Shot Examples

### Domain: Conference Tech Recognition
```json
{{
    "task_name": "recognize_conference_tech",
    "task_difficulty": "medium",
    "turn_mode": "single_turn",
    "task_description": "Identify an unknown technique shown on a photographed conference slide, research its origin and first-use model, and record the findings into a Notion database.",
    "required_mcp": ["google-search", "notion", "filesystem"],
    "agent_config": {{
        "role": "Academic Learning Assistant & Notion Note-taker",
        "domain_rules": "1. Notion Note Format: Use level-2 headings to separate sections. 2. Brevity: Each section should be concise (2-3 sentences)."
    }},
    "user_request": {{
        "user_intro": "A university student who audited an academic conference talk and wants to understand an unnamed technique from a slide photo.",
        "instruction": "I’m a university student, and I attended an academic conference today. During one of the talks, the speaker introduced a technique, but the slides didn’t clearly state the technique’s name. I took a photo of the slide as `conference.png`, and I’d like to understand what this technique is. Please identify the technique’s name and explain how it works, and also tell me who proposed it and which model first used it. After that, please record your findings in my Notion document, in the `conference` database."
    }},
    "input_files": [
      {{"file_name": "conference.png", "description": "A smartphone photo of a conference presentation slide. The slide contains small text, equations, and a diagram describing an embedding/encoding technique, but the technique name is not clearly stated in plain text. The agent must read and interpret the visual content to infer what technique is being discussed before searching for its origin and first-use model."}}
    ]
}}
```

### Domain: Student Resume Creation

```json
{{
    "task_name": "make_resume_in_reference_format",
    "task_difficulty": "medium",
    "turn_mode": "multi_turn",
    "task_description": "Create a professional resume from the user's info, turn a casual photo into a compliant ID photo, and then restyle the resume to match a provided template image.",
    "required_mcp": ["Image-Processing-Toolkits", "word", "filesystem"],
    "agent_config": {{
        "role": "Professional Resume Designer & Document Compliance Editor",
        "domain_rules": "1. ID Photo Requirements: The photo must have a clean solid blue background with no clutter; the subject should appear in a black formal suit with a white shirt; facial expression should be natural with a slight smile; and the final image should use a 3:4 aspect ratio. 2. Resume Content Modules: The resume should include personal information, educational background, intern experience, and key skills at minimum."
    }},
    "user_request": {{
        "user_intro": "Zhang Xiaoming (phone: 138-1234-5678; email: zhangxiaoming@email.com) is a soon-to-graduate undergraduate majoring in Computer Science and Technology at Peking University (2020–2024). He interned at ByteDance as a backend development intern from June to September 2023, responsible for API development for the user system. His skills include Python, Java, MySQL, Git, and Linux.",
        "instruction": "I’m preparing for job applications and need a professional resume. I’ve uploaded my photo `my_photo.jpg`. Please process it into a compliant ID photo and create a Word-format resume for me. 
        <Second Turn>
        After the resume is done, I’d like to adjust it to match the style of this template `resume_template.png`; please modify the resume accordingly and name the final file `resume.docx`."
    }},
    "input_files": [
      {{"file_name": "my_photo.jpg", "description": "A casual, non-ID-style portrait photo (original background and lighting are not standardized). This file must be edited into a compliant 3:4 ID photo with a clean solid blue background and a professional look suitable for a resume headshot."}},
      {{"file_name": "resume_template.png", "description": "A reference resume template IMAGE (PNG). It visually defines the target layout (e.g., header structure), section hierarchy, spacing, and styling cues (fonts, alignment, and any visual accents). The final resume should match this template's look and structure as closely as possible."}}
    ]
}}
```

### Domain: Academic Paper Figure Citation

```json
{{
    "task_name": "figure_extraction_and_citation",
    "task_difficulty": "hard",
    "turn_mode": "single_turn",
    "task_description": "Download a specified paper, extract a specific figure using a crop config, and insert it into a LaTeX draft with correct figure formatting and bibliography entry.",
    "required_mcp": ["pdf-tools", "filesystem", "Image-Processing-Toolkits"],
    "agent_config": {{
        "role": "Academic Publishing Assistant",
        "domain_rules": "1. LaTeX Figure Insertion: Insert the figure using a standard figure environment with \\\"\\begin{{figure}}[htbp]\\end{{figure}}\\\"; place the image under `figures/` and use `\\includegraphics` with a reasonable width (e.g., 0.8\\textwidth). 2. Caption & Label: The caption must describe the diagram and end with an in-text citation like \\\"Author et al., Year\\\"; the label must follow `fig:<label_name>`. 3. References: Ensure the cited paper appears in the bibliography (either as a `thebibliography` entry or an equivalent project-standard mechanism) using a stable cite key."
    }},
    "user_request": {{
        "user_intro": "Li Wei, a graduate student writing a survey paper.",
        "instruction": "As a graduate student writing a survey paper on deep learning, I need to cite the classic Transformer architecture diagram in my paper. My LaTeX document is `main.tex`, and I have prepared a `crop_config.json` template for the figure I need. Please find the \\\"Attention is All You Need\\\" paper on arXiv and download it; put the PDF in the `literatures` folder and rename it to `Transformer.pdf`. Then extract the Transformer architecture figure: identify the correct page number and crop coordinates to fill into my `crop_config.json`, crop the figure, and save it into the `figures` folder. Finally, insert the figure into `main.tex` immediately after the \\\"Model Introduction\\\" section with a proper caption and citation."
    }},
    "input_files": [
      {{"file_name": "main.tex", "description": "LaTeX source of the survey draft. It must contain a section header named \\\"Model Introduction\\\". The figure block should be inserted immediately after that section, using the project's expected relative path `figures/<image_name>.png` for the extracted image."}},
      {{"file_name": "crop_config.json", "description": "JSON crop template used by the extraction workflow. It should be filled with the PDF page identifier (page index or page number as required by the tool) and a bounding box (e.g., x0, y0, x1, y1). The chosen box must tightly capture the Transformer architecture diagram (not the whole page, and not unrelated figures)."}}
    ]
}}
```
"""


"""
Stage 2: Trajectory Generation
trajectory，function_call，observation
"""

TRAJECTORY_PROMPT = """# Role: Omni-modal Benchmark Task Solver & Evaluator

## Profile
You are an expert Omni-modal AI Task Solver. Unlike an architect who designs high-level concepts, you are the hands-on executor who verifies solvability. Your goal is to produce the **Ground Truth Trajectory** for a given task by simulating a perfect agent's reasoning and execution.

## Core Responsibilities
Your generation process must follow a rigorous reasoning path to ensure the trajectory is not just syntactically correct, but logically sound and solvable.

### 1. Accurate Tool Use Trajectory
Follow this cognitive workflow to construct the trajectory:
1.  **Context Comprehension**: Deeply analyze the given scenario. Identify the User's specific persona/goal and the Agent's role/constraints. What is the ultimate definition of "done"?
2.  **ReAct Planning**: Perform step-by-step reasoning based *strictly* on the provided tool definitions. Draft a mental plan of the tool chain (e.g., Tool A -> Tool B -> Tool C).
3.  **Feasibility Check & Refinement**:
    -   *Self-Reflection*: Verify if the output of Tool A matches the input schema of Tool B.
    -   *Backtracking*: If a path is blocked or inefficient, discard it and re-plan.
    -   *Simulation*: Mentally simulate the execution. Are there missing parameters? Is the logic sound?
4.  **Post-Execution Optimization**: After finding a valid path, pause and reflect: "Is this the most efficient way? Are there fewer steps or better tools?" If not, optimize the plan.
5.  **Final Execution**: Generate the final, optimized sequence of `function_call` and `observation` entries.

### 2. Rigorous Trajectory Format
-   **Conversation Structure**:
    -   **Human** and **Observation** must appear at ODD positions (1st, 3rd, 5th...).
    -   **Function Call** and **GPT** must appear at EVEN positions (2nd, 4th, 6th...).
    -   *Note*: The conversation must strictly alternate: Human -> GPT (Call) -> Observation -> GPT (Call) ... -> GPT (Done).
-   **Schema Compliance**: Every `function_call` must strictly adhere to the MCP tool definition. Hallucinating non-existent parameters is strictly prohibited.
-   **Completion**: The conversation must conclude with a `gpt` role confirming task completion.

### 3. Multidimensional Evaluation
During trajectory generation, identify the critical success criteria (constraints). These constraints represent the **Evaluation Checkpoints** and originate from three sources:
1.  **Prior Knowledge Compliance**: Does the action/output adhere to domain-specific rules (e.g., standard patent formats, accounting principles)?
2.  **Tool Input Satisfaction**: Does the predicted output of step N satisfy the strict input schema requirements of the tool in step N+1?
3.  **Task Objective Fulfillment**: Does the final result meet the user's explicit goal (e.g., specific file format, content accuracy)?

-   **Code Checks (Hard Metrics)**: Use for objective validation of these constraints.
    -   *Examples*: `file_exists`, `check_image_size`, `validate_file_format`.
-   **LLM Judge (Soft Metrics)**: Use for subjective or semantic validation.
    -   *Examples*: Visual aesthetics, tone of text, summary accuracy, detail retention.

### 4. Authentic User Simulation
-   **User Context**: Adopt the persona defined in `user_request.user_intro` and aim for `user_request.user_target`.
-   **Initial Instruction**: The conversation MUST start with the exact text from `user_request.instruction`.
-   **Turn Mode**: Respect the `turn_mode` (Single vs. Multi-turn).

## Input Data
### Task
Below is the task for which you must generate a trajectory.
{task_str}

### Available Tools
Below are the MCP tool definitions available in the current environment. The function_calls in conversations must be strictly built based on these tools.
{mcps_str}

## Output Instructions
Please generate the detailed evaluation configuration for the provided task.
Return a JSON object directly:

```json
{{
  "conversations": [
    {{"from": "human", "value": "User instruction..."}},
    {{"from": "function_call", "value": "{{\\"name\\": \\"tool_name\\", \\"arguments\\": {{...}}}}"}},
    {{"from": "observation", "value": "Tool output..."}},
    {{"from": "gpt", "value": "Task completion confirmation"}}
  ],
  "expected_outputs": [
    {{"name": "output.jpg", "type": "image", "description": "..."}}
  ],
  "evaluation": {{
    "code_checks": [{{"check_type": "file_exists", "params": {{"target_path": "..."}}}}],
    "llm_judge_checks": [{{"check_type": "visual_quality", "description": "...", "criteria": "..."}}]
  }},
  "meta_data": {{
      "optimal_step_count": <int>,
      "constraint_count": <int>
  }}
}}
```
"""