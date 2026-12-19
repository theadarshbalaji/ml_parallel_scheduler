"""Generate task sets for the scheduler experiments.

Three workloads:
  uniform     300 tasks, input_size uniform in [50, 200]                  (the original design)
  heavytail   300 tasks, 90% small [50, 150], 10% large [250, 450]
  stragglers   60 tasks, 85% small [100, 250], 15% very large [800, 1200]  (few, long tasks)

Each workload gets a TRAIN set (used only to fit the runtime model) and a separate EVAL set
(scheduled in the experiments), generated with different seeds so the model is always
evaluated on tasks it has never seen.

Usage: python generate_task_data.py
"""
import csv
import os
import random

OP_TYPES = ["CPU", "IO", "Mixed"]


def make_tasks(n, seed, workload):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        if workload == "uniform":
            size = rng.randint(50, 200)
        elif workload == "heavytail":
            size = rng.randint(250, 450) if rng.random() < 0.10 else rng.randint(50, 150)
        else:  # stragglers
            size = rng.randint(800, 1200) if rng.random() < 0.15 else rng.randint(100, 250)
        rows.append((i, size, rng.choice(OP_TYPES)))
    return rows


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "input_size", "op_type"])
        w.writerows(rows)
    print(f"wrote {len(rows)} tasks -> {path}")


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    for workload, base_seed, n_train, n_eval in (("uniform", 1, 300, 300),
                                                 ("heavytail", 2, 300, 300),
                                                 ("stragglers", 3, 200, 60)):
        write(f"data/{workload}_train_tasks.csv", make_tasks(n_train, base_seed * 100, workload))
        write(f"data/{workload}_eval_tasks.csv", make_tasks(n_eval, base_seed * 100 + 1, workload))
