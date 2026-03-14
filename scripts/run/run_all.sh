#!/bin/bash

# Script for running ALL tasks in local environment (non-containerized)
# Usage: ./run_all.sh [tasks_folder] [dump_path] [modelname] [provider] [maxstep] [eval_config]

# Optional: set unified provider env vars
TOBENCH_OPENAI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
TOBENCH_OPENAI_API_KEY="sk-35460141dbb04e74bb454201cfc13c90"
export TOBENCH_OPENAI_BASE_URL
export TOBENCH_OPENAI_API_KEY

# Parse command line arguments
TASKS_FOLDER="${1:-test}"           # tasks folder under tasks/ directory
DUMP_PATH="${2:-./outputs}"         # output directory
MODEL_NAME="${3:-qwen-flash}"       # model name
PROVIDER="${4:-unified}"            # provider
MAX_STEPS="${5:-100}"               # max steps
EVAL_CONFIG="${6:-scripts/formal_run_v0.json}"  # eval config

# Get project root directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$PROJECT_ROOT"

# Check tasks folder exists
TASKS_DIR="$PROJECT_ROOT/tasks/$TASKS_FOLDER"
if [ ! -d "$TASKS_DIR" ]; then
    echo "Error: Tasks folder not found: $TASKS_DIR"
    exit 1
fi

mkdir -p "$DUMP_PATH"

echo "🚀 Starting batch evaluation (local, non-containerized)..."
echo "📁 Tasks folder: $TASKS_FOLDER"
echo "🤖 Model: $MODEL_NAME ($PROVIDER)"
echo "📁 Dump path: $DUMP_PATH"
echo "⚙️  Max steps: $MAX_STEPS"
echo "📋 Eval config: $EVAL_CONFIG"
echo ""

# Find all task directories (each subdirectory in TASKS_FOLDER is a task)
TASK_DIRS=$(find "$TASKS_DIR" -mindepth 1 -maxdepth 1 -type d | sort)
TOTAL_TASKS=$(echo "$TASK_DIRS" | wc -l)
CURRENT=0
PASSED=0
FAILED=0

echo "📊 Found $TOTAL_TASKS tasks to execute"
echo "========================================"
echo ""

# Execute each task sequentially
for TASK_PATH in $TASK_DIRS; do
    TASK_NAME=$(basename "$TASK_PATH")
    TASK_DIR="$TASKS_FOLDER/$TASK_NAME"
    CURRENT=$((CURRENT + 1))
    
    echo "[$CURRENT/$TOTAL_TASKS] Running task: $TASK_DIR"
    echo "----------------------------------------"
    
    # Create output directory for this task
    OUTPUT_FOLDER="$DUMP_PATH/$TASKS_FOLDER/$TASK_NAME"
    mkdir -p "$OUTPUT_FOLDER"
    RUN_LOG="$OUTPUT_FOLDER/run.log"
    
    # Execute the task using main.py directly
    python3 main.py \
        --eval_config "$EVAL_CONFIG" \
        --task_dir "$TASK_DIR" \
        --max_steps_under_single_turn_mode "$MAX_STEPS" \
        --model_short_name "$MODEL_NAME" \
        --provider "$PROVIDER" \
        --debug 2>&1 | tee "$RUN_LOG"
    
    EXIT_CODE=$?
    
    if [ $EXIT_CODE -eq 0 ]; then
        echo "✓ Task $TASK_DIR completed successfully"
        PASSED=$((PASSED + 1))
    else
        echo "✗ Task $TASK_DIR failed with exit code: $EXIT_CODE"
        FAILED=$((FAILED + 1))
    fi
    echo ""
done

echo "========================================"
echo "� Batch Evaluation Summary"
echo "========================================"
echo "Total tasks: $TOTAL_TASKS"
echo "Passed: $PASSED"
echo "Failed: $FAILED"
echo ""

# Post-processing: Aggregate results
echo "📋 Post-processing: Aggregating results..."

# 1. Aggregate all run logs
echo "📝 Aggregating run logs..."
find "$DUMP_PATH" -name "run.log" -type f -exec cat {} \; > "$DUMP_PATH/run_all.log" 2>/dev/null
echo "✅ Run logs saved to: $DUMP_PATH/run_all.log"

# 2. Aggregate all eval_res.json files
echo "📝 Creating eval_res_all.jsonl..."
find "$DUMP_PATH" -name "eval_res.json" -type f -exec sh -c 'jq -c . "$1"' _ {} \; > "$DUMP_PATH/eval_res_all.jsonl" 2>/dev/null
echo "✅ Evaluation results saved to: $DUMP_PATH/eval_res_all.jsonl"

# 3. Aggregate all traj_log.json files
echo "📝 Creating traj_log_all.jsonl..."
find "$DUMP_PATH" -name "traj_log.json" -type f -exec sh -c 'cat "$1" && echo' _ {} \; > "$DUMP_PATH/traj_log_all.jsonl" 2>/dev/null
echo "✅ Trajectory logs saved to: $DUMP_PATH/traj_log_all.jsonl"

echo ""
echo "📊 Batch evaluation completed!"
echo "📁 All results saved to: $DUMP_PATH"
echo "📋 Key files:"
echo "  - eval_res_all.jsonl: All evaluation results"
echo "  - traj_log_all.jsonl: All trajectory logs"
echo "  - run_all.log: All task run logs"

# Return non-zero if any task failed
if [ $FAILED -gt 0 ]; then
    exit 1
fi
exit 0