#!/bin/bash
set -e

# Script for running all tasks in a domain in PARALLEL
# Usage: ./run_parallel.sh <domain_dir> [concurrency] [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config] [timeout_minutes]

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
concurrency=${2:-"4"}
runmode=${3:-"normal"}
dump_path=${4:-"./outputs"}
modelname=${5:-"qwen-flash"}
provider=${6:-"unified"}
maxstep=${7:-"50"}
eval_config=${8:-"scripts/formal_run_v0.json"}
timeout_minutes=${9:-"10"}

# Check required arguments
if [ -z "$domain_dir_arg" ]; then
    echo "Usage: $0 <domain_dir> [concurrency] [runmode] [dump_path] [modelname] [provider] [maxstep] [eval_config] [timeout_minutes]"
    echo "Example: $0 Customer_Service 4 normal ./outputs qwen-flash unified 50 scripts/formal_run_v0.json 10"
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
echo "Concurrency: $concurrency"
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

# Create a directory for tracking status (preserved in dump_path)
STATUS_DIR="${dump_path}/${domain_dir_arg}/status"
mkdir -p "$STATUS_DIR"
echo "Tracking status in $STATUS_DIR"

# Initialize counters (files to track count)
echo "0" > "$STATUS_DIR/completed"
echo "0" > "$STATUS_DIR/failed"
echo "0" > "$STATUS_DIR/timeout"

# Function to run a single task with timeout
run_single_task() {
    local task_dir=$1
    local task_name=$(basename "$task_dir")
    local task_full_path="${domain_dir_arg}/${task_name}"
    local timeout_seconds=$((timeout_minutes * 60))
    
    # Prepare output paths
    local output_folder="${dump_path}/${domain_dir_arg}/${task_name}"
    mkdir -p "$output_folder"
    local run_log_path="${output_folder}/run.log"

    echo "[$(date '+%H:%M:%S')] Starting $task_name"

    # Build the command
    local CMD="uv run python3 main.py \
        --task_dir \"$task_full_path\" \
        --model_short_name \"$modelname\" \
        --provider \"$provider\" \
        --max_steps_under_single_turn_mode \"$maxstep\" \
        --eval_config \"$eval_config\" \
        --dump_path \"$output_folder\""

    # Execute with timeout
    local exit_code=0
    
    if [ "$runmode" = "quickstart" ]; then
        # In quickstart mode, just run (might clutter stdout)
        timeout --foreground $timeout_seconds bash -c "$CMD" > "$run_log_path" 2>&1 || exit_code=$?
    else
        # In normal mode, redirect to log file to avoid stdout interleaving
        timeout --foreground $timeout_seconds bash -c "$CMD" > "$run_log_path" 2>&1 || exit_code=$?
    fi

    # Check execution result
    if [ $exit_code -eq 124 ]; then
        echo "[$(date '+%H:%M:%S')] ✗ $task_name TIMED OUT"
        echo "1" >> "$STATUS_DIR/timeout"
        echo "Task timed out" >> "$run_log_path"
        echo "[$(date '+%H:%M:%S')] $task_name: TIMED OUT" > "$STATUS_DIR/${task_name}.status"
    elif [ $exit_code -eq 0 ]; then
        echo "[$(date '+%H:%M:%S')] ✓ $task_name COMPLETED"
        echo "1" >> "$STATUS_DIR/completed"
        echo "[$(date '+%H:%M:%S')] $task_name: COMPLETED" > "$STATUS_DIR/${task_name}.status"
    else
        echo "[$(date '+%H:%M:%S')] ✗ $task_name FAILED (Code: $exit_code)"
        echo "1" >> "$STATUS_DIR/failed"
        echo "Task failed with exit code $exit_code" >> "$run_log_path"
        echo "[$(date '+%H:%M:%S')] $task_name: FAILED (Code: $exit_code)" > "$STATUS_DIR/${task_name}.status"
    fi
}

export -f run_single_task
export domain_dir_arg runmode dump_path modelname provider maxstep eval_config timeout_minutes STATUS_DIR
export TOBENCH_OPENAI_BASE_URL TOBENCH_OPENAI_API_KEY

# Execute tasks in parallel
# Use a simple job control loop
count=0
total=${#task_dirs[@]}

for task_dir in "${task_dirs[@]}"; do
    run_single_task "$task_dir" &
    
    # Track background jobs
    count=$((count + 1))
    
    # If we reached concurrency limit, wait for one to finish
    while (( $(jobs -r | wc -l) >= concurrency )); do
        sleep 1
    done
done

# Wait for all jobs to finish
wait

# Aggregate results
completed_count=$(wc -l < "$STATUS_DIR/completed")
failed_count=$(wc -l < "$STATUS_DIR/failed")
timeout_count=$(wc -l < "$STATUS_DIR/timeout")
# subtract 1 because we initialized with "0" line (actually no, we echoed "0" initially but then appended "1"s. 
# Ah, I see `wc -l` counts lines. 
# Initialization: `echo "0" > file`. That's 1 line.
# Append: `echo "1" >> file`.
# So total lines - 1 is the count. Or just don't initialize with 0, or empty file.
# Let's re-read the values properly.
# Actually simpler: just grep -c "1"
completed_tasks=$(grep -c "1" "$STATUS_DIR/completed" || true)
failed_tasks=$(grep -c "1" "$STATUS_DIR/failed" || true)
timeout_tasks=$(grep -c "1" "$STATUS_DIR/timeout" || true)

# Status tracking directory is preserved for debugging
# rm -rf "$STATUS_DIR"

# Generate detailed report
report_file="${dump_path}/${domain_dir_arg}/execution_report.txt"
echo "Execution Report - $(date)" > "$report_file"
echo "========================================" >> "$report_file"
if ls "$STATUS_DIR"/*.status 1> /dev/null 2>&1; then
    cat "$STATUS_DIR"/*.status | sort >> "$report_file"
else
    echo "No task status files found." >> "$report_file"
fi
echo "========================================" >> "$report_file"

# Print summary
echo ""
echo "========================================"
echo "Execution Summary"
echo "========================================"
echo "Total tasks: $total"
echo "Completed: $completed_tasks"
echo "Failed: $failed_tasks"
echo "Timed out: $timeout_tasks"
echo "========================================"
echo "Detailed report saved to: $report_file"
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
