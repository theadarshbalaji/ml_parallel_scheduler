#!/usr/bin/env bash
# Full pipeline: generate tasks -> profile -> train/predict -> real runs -> simulation -> plots
set -euo pipefail
cd "$(dirname "$0")"
THREADS="${THREADS:-1 2 4 8 16}"

mkdir -p build results
javac -d build src/*.java
python3 generate_task_data.py

for w in uniform heavytail stragglers; do
  java -cp build ProfileTasks "data/${w}_train_tasks.csv" "data/${w}_train_profiled.csv"
  java -cp build ProfileTasks "data/${w}_eval_tasks.csv"  "data/${w}_eval_profiled.csv"
  python3 ml/train_and_predict.py "$w"
  java -cp build ExperimentRunner "data/${w}_eval_scheduled.csv" "results/${w}_real_runs.csv" $THREADS
  python3 ml/simulate_makespan.py "$w"
done

python3 ml/plot_results.py
