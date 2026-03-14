#!/bin/bash
set -e

# Script for running a single task in local environment (non-containerized)
# Usage: ./run_test.sh <task_dir> [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config]

# Load environment variables from .env file
if [ -f ".env" ]; then
    echo "Loading environment variables from .env file..."
    set -a
    source .env
    set +a
fi

# Use environment variables with fallback values
TOBENCH_OPENAI_BASE_URL=${CANDIDATE_BASE_URL}
TOBENCH_OPENAI_API_KEY=${CANDIDATE_API_KEY}
export TOBENCH_OPENAI_BASE_URL
export TOBENCH_OPENAI_API_KEY

# Parse command line arguments
task_dir_arg=$1
runmode=${2:-"normal"}
dump_path=${3:-"./outputs"}
modelname=${4:-"qwen-flash"}
provider=${5:-"unified"}
maxstep=${6:-"50"}
eval_config=${7:-"scripts/run_config.json"}

# Check required arguments
if [ -z "$task_dir_arg" ]; then
    echo "Usage: $0 <task_dir> [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config]"
    echo "Example: $0 test/modify_pic normal ./outputs qwen3-omni-flash unified 50"
    exit 1
fi

# Get project root directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$PROJECT_ROOT"

# Check task directory exists
TASK_DIR="$PROJECT_ROOT/tasks/$task_dir_arg"
if [ ! -d "$TASK_DIR" ]; then
    echo "Error: Task directory not found: $TASK_DIR"
    exit 1
fi

echo "Project root: $PROJECT_ROOT"
echo "Task directory: $task_dir_arg"
echo "Run mode: $runmode"
echo "Model name: $modelname"
echo "Provider: $provider"
echo "Max steps: $maxstep"
echo "Eval config: $eval_config"

# Parse task domain and name
taskdomain=${task_dir_arg%/*}
taskname=${task_dir_arg#*/}

# Create output directories
output_folder="${dump_path}/${taskdomain}/${taskname}"
mkdir -p "$output_folder"

# Set up log paths
run_log_path="${output_folder}/run.log"

echo "Output folder: $output_folder"
echo "Run log: $run_log_path"
echo ""

# Prepare necessary configuration (if needed)
echo "Setting up local environment..."

# Copy configuration files if they exist
for dir in ~/.gmail-mcp ~/.calendar-mcp; do
    if [ -d "$PROJECT_ROOT/configs" ]; then
        mkdir -p "$dir" 2>/dev/null || true
        if [ -f "$PROJECT_ROOT/configs/gcp-oauth.keys.json" ]; then
            cp "$PROJECT_ROOT/configs/gcp-oauth.keys.json" "$dir/" 2>/dev/null || true
        fi
        if [ -f "$PROJECT_ROOT/configs/google_credentials.json" ]; then
            cp "$PROJECT_ROOT/configs/google_credentials.json" "$dir/credentials.json" 2>/dev/null || true
        fi
    fi
done

echo "✓ Local environment setup completed"
echo ""

# Build the command to execute
CMD="uv run python3 main.py \
    --eval_config $eval_config \
    --task_dir $task_dir_arg \
    --max_steps_under_single_turn_mode $maxstep \
    --model_short_name $modelname \
    --provider $provider \
    --dump_path $output_folder"

echo "Executing command: $CMD"
echo ""

# Execute the command and capture output
echo "Starting task execution..."
if [ "$runmode" = "quickstart" ]; then
    # In quickstart mode, show output directly
    $CMD
    EXEC_EXIT_CODE=$?
else
    # In normal mode, tee output to log file
    $CMD 2>&1 | tee "$run_log_path"
    EXEC_EXIT_CODE=$?
fi

echo ""
if [ $EXEC_EXIT_CODE -eq 0 ]; then
    echo "✓ Task executed successfully, exit code: $EXEC_EXIT_CODE"
else
    echo "✗ Task execution failed, exit code: $EXEC_EXIT_CODE"
fi

# Display log information
if [ -f "$run_log_path" ] && [ "$runmode" != "quickstart" ]; then
    echo ""
    echo "=== Task run log (last 20 lines) ==="
    tail -20 "$run_log_path"
    echo ""
    echo "=== Full log available at: $run_log_path ==="
fi

echo ""
echo "Task execution completed."
echo "Output folder: $output_folder"

exit $EXEC_EXIT_CODE
