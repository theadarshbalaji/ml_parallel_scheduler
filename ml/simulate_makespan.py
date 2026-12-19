"""Deterministic list-scheduling simulation using the measured task runtimes.

Removes OS noise and hardware limits: m identical workers each take the next task from the
queue as soon as they are free (exactly what a fixed thread pool does). Lets us look at
1-32 workers even on a small machine, and compare against the classic lower bound
LB = max(total_work / m, longest_task).

Usage: python ml/simulate_makespan.py uniform|heavytail|stragglers
"""
import heapq
import os
import sys

import numpy as np
import pandas as pd

workload = sys.argv[1]
df = pd.read_csv(f"data/{workload}_eval_scheduled.csv")
runtime = df["profiled_runtime_ms"].to_numpy()
WORKERS = [1, 2, 4, 8, 16, 32]
RANDOM_REPS = 200


def makespan(order, m):
    free_at = [0.0] * m
    for i in order:
        t = heapq.heappop(free_at)
        heapq.heappush(free_at, t + runtime[i])
    return max(free_at)


orders = {
    "FIFO": np.arange(len(df)),
    "ML_LPT": np.argsort(-df["predicted_runtime_ms"].to_numpy(), kind="stable"),
    "ORACLE_LPT": np.argsort(-runtime, kind="stable"),
}
rng = np.random.default_rng(0)
rows = []
for m in WORKERS:
    lb = max(runtime.sum() / m, runtime.max())
    for name, order in orders.items():
        rows.append((name, m, makespan(order, m), lb))
    rand = [makespan(rng.permutation(len(df)), m) for _ in range(RANDOM_REPS)]
    rows.append(("RANDOM", m, float(np.mean(rand)), lb))

out = pd.DataFrame(rows, columns=["policy", "workers", "makespan_ms", "lower_bound_ms"])
out["vs_lower_bound"] = out["makespan_ms"] / out["lower_bound_ms"]
os.makedirs("results", exist_ok=True)
out.to_csv(f"results/{workload}_simulated.csv", index=False)
print(out.pivot(index="workers", columns="policy", values="vs_lower_bound").round(3))
