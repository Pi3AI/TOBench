#!/bin/bash
set -e

# Script for running all tasks in a domain sequentially
# Usage: ./run_sequential.sh <domain_dir> [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config]
# Each task has a maximum execution time of 20 minutes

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
domain_dir_arg=$1
runmode=${2:-"normal"}
dump_path=${3:-"./outputs"}
modelname=${4:-"qwen-flash"}
provider=${5:-"unified"}
maxstep=${6:-"50"}
eval_config=${7:-"scripts/formal_run_v0.json"}
timeout_minutes=${8:-"10"}

# Handle case where provider is omitted (backward compatibility)
# If $5 looks like a number, it's actually maxstep and provider was skipped
if [[ "$provider" =~ ^[0-9]+$ ]]; then
    maxstep=$provider
    provider="unified"
    eval_config=${6:-"scripts/formal_run_v0.json"}
    timeout_minutes=${7:-"10"}
fi

# Check required arguments
if [ -z "$domain_dir_arg" ]; then
    echo "Usage: $0 <domain_dir> [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config] [timeout_minutes]"
    echo "Example: $0 Customer_Service normal ./outputs qwen3-omni-flash unified 50 scripts/formal_run_v0.json 10"
    exit 1
fi

# Get project root directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$PROJECT_ROOT"

# Check domain directory exists
DOMAIN_DIR="$PROJECT_ROOT/tasks/$domain_dir_arg"
if [ ! -d "$DOMAIN_DIR" ]; then
    echo "Error: Domain directory not found: $DOMAIN_DIR"
    exit 1
fi

echo "Project root: $PROJECT_ROOT"
echo "Domain directory: $domain_dir_arg"
echo "Run mode: $runmode"
echo "Model name: $modelname"
echo "Provider: $provider"
echo "Max steps: $maxstep"
echo "Eval config: $eval_config"
echo "Timeout per task: ${timeout_minutes} minutes"
echo ""

# Get all task directories in the domain
task_dirs=()
while IFS= read -r -d '' task; do
    task_dirs+=("$task")
done < <(find "$DOMAIN_DIR" -mindepth 1 -maxdepth 1 -type d -print0 | sort -z)

# Check if there are any tasks
if [ ${#task_dirs[@]} -eq 0 ]; then
    echo "Error: No task directories found in $DOMAIN_DIR"
    exit 1
fi

echo "Found ${#task_dirs[@]} tasks to execute"
echo ""

# Initialize counters
total_tasks=${#task_dirs[@]}
completed_tasks=0
failed_tasks=0
timeout_tasks=0

# Function to run a single task with timeout
run_single_task() {
    local task_dir=$1
    local task_name=$(basename "$task_dir")
    local task_full_path="${domain_dir_arg}/${task_name}"
    local timeout_seconds=$((timeout_minutes * 60))

    echo "========================================"
    echo "Task [$((completed_tasks + failed_tasks + timeout_tasks + 1))/$total_tasks]: $task_full_path"
    echo "========================================"
    echo "Start time: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "Timeout: ${timeout_minutes} minutes"
    echo ""

    # Prepare output paths
    output_folder="${dump_path}/${domain_dir_arg}/${task_name}"
    mkdir -p "$output_folder"
    run_log_path="${output_folder}/run.log"

    # Build the command
    CMD="uv run python3 main.py \
        --task_dir \"$task_full_path\" \
        --model_short_name \"$modelname\" \
        --provider \"$provider\" \
        --max_steps_under_single_turn_mode \"$maxstep\" \
        --eval_config \"$eval_config\" \
        --dump_path \"$output_folder\" 

    echo "Executing command: $CMD"
    echo ""

    # Execute with timeout
    local exit_code=0
    local timed_out=0

    if [ "$runmode" = "quickstart" ]; then
        # In quickstart mode, show output directly
        timeout --foreground $timeout_seconds bash -c "$CMD" 2>&1 || exit_code=$?
    else
        # In normal mode, tee output to log file
        # Use trap to handle Ctrl+C properly
        trap 'kill $(jobs -p) 2>/dev/null; exit 130' INT TERM

        timeout --foreground $timeout_seconds bash -c "$CMD" 2>&1 | tee "$run_log_path" &
        TEE_PID=$!
        wait $TEE_PID
        exit_code=$?
    fi

    # Check if timeout occurred
    if [ $exit_code -eq 124 ]; then
        timed_out=1
        timeout_tasks=$((timeout_tasks + 1))
        echo ""
        echo "✗ Task timed out after ${timeout_minutes} minutes"
        echo "Task was terminated due to timeout"
    elif [ $exit_code -eq 0 ]; then
        completed_tasks=$((completed_tasks + 1))
        echo ""
        echo "✓ Task completed successfully"
    else
        failed_tasks=$((failed_tasks + 1))
        echo ""
        echo "✗ Task failed with exit code: $exit_code"
    fi

    # Display log information
    if [ -f "$run_log_path" ] && [ "$runmode" != "quickstart" ]; then
        echo ""
        echo "=== Task run log (last 20 lines) ==="
        tail -20 "$run_log_path"
        echo ""
        echo "=== Full log available at: $run_log_path ==="
    fi

    echo "End time: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
}

# Execute tasks sequentially
for task_dir in "${task_dirs[@]}"; do
    run_single_task "$task_dir"
done

# Print summary
echo "========================================"
echo "Execution Summary"
echo "========================================"
echo "Total tasks: $total_tasks"
echo "Completed: $completed_tasks"
echo "Failed: $failed_tasks"
echo "Timed out: $timeout_tasks"
echo "========================================"
echo "All tasks execution completed."
echo "Output folder: ${dump_path}/${domain_dir_arg}/"
echo ""

# Exit with appropriate code
if [ $timeout_tasks -gt 0 ]; then
    exit 124
elif [ $failed_tasks -gt 0 ]; then
    exit 1
else
    exit 0
fi
