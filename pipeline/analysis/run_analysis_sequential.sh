#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ANALYSIS_SCRIPT="${REPO_ROOT}/pipeline/analysis/analyse_failed_logs.py"
OUTPUTS_DIR="${REPO_ROOT}/outputs"

MODELS=(
  # qwen36
  qwen36
  # kimik25
  # glm46v
  # minimax
  # gemini3pro
  # gemini31pro
  # gpt4o
  # gpt5
  # gpt52
  # opus46
  # sonnet46
  # haiku45
  # Qwen3_VL_2B
  # Qwen3_VL_4B
  # Qwen3_VL_8B
  # Qwen3_VL_30B
  # Qwen3_VL_30B_A3B_Thinking
)

for model in "${MODELS[@]}"; do
  input_jsonl="${OUTPUTS_DIR}/${model}_analysis.jsonl"
  output_jsonl="${OUTPUTS_DIR}/${model}_analysis_output.jsonl"

  if [[ ! -f "${input_jsonl}" ]]; then
    echo "[SKIP] Input file not found: ${input_jsonl}"
    continue
  fi

  echo "[RUN ] ${model}"
  uv run python "${ANALYSIS_SCRIPT}" \
    --input_jsonl "${input_jsonl}" \
    --output_jsonl "${output_jsonl}"
  echo "[DONE] ${model} -> ${output_jsonl}"
  echo

done

echo "All model analyses completed."
