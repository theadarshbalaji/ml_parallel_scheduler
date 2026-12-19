"""Charts for the README and report (writes images/*.png).

Usage: python ml/plot_results.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

WORKLOADS = [("uniform", "Uniform (300 short tasks)"),
             ("heavytail", "Heavy tail (300 tasks, 10% large)"),
             ("stragglers", "Stragglers (60 tasks, 15% very long)")]
POLICIES = ["FIFO", "RANDOM", "ML_LPT", "ORACLE_LPT"]
LABEL = {"FIFO": "FIFO", "RANDOM": "Random", "ML_LPT": "ML (predicted LPT)", "ORACLE_LPT": "Oracle LPT"}
COLOR = {"FIFO": "#257de0", "RANDOM": "#f47230", "ML_LPT": "#00b894", "ORACLE_LPT": "#6a4ce2"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({"font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.fonttype": "none"})
os.makedirs("images", exist_ok=True)

# 1. Simulation: makespan relative to the theoretical lower bound
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
for ax, (w, title) in zip(axes, WORKLOADS):
    df = pd.read_csv(f"results/{w}_simulated.csv")
    for p in POLICIES:
        d = df[df.policy == p].sort_values("workers")
        ax.plot(d.workers, (d.vs_lower_bound - 1) * 100, marker="o", ms=6, lw=2, color=COLOR[p], label=LABEL[p])
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8, 16, 32]); ax.set_xticklabels([1, 2, 4, 8, 16, 32])
    ax.set_title(title, color=INK, fontsize=12, loc="left")
    ax.set_xlabel("Worker threads")
    ax.grid(True, color=GRID); ax.set_axisbelow(True)
axes[0].set_ylabel("Makespan above lower bound (%)")
axes[0].legend(frameon=False, loc="upper left")
fig.suptitle("Simulated makespan using measured task runtimes (lower is better)", x=0.01, ha="left", color=INK, fontsize=14, weight="bold")
fig.tight_layout()
fig.savefig("images/simulated_makespan.png", dpi=150)

# 2. Real hardware runs at each thread count that fits the machine's cores
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
for ax, (w, title) in zip(axes, WORKLOADS):
    df = pd.read_csv(f"results/{w}_real_runs.csv")
    df = df[df.threads <= df.cores_available]
    threads = sorted(df.threads.unique())
    width = 0.8 / len(POLICIES)
    for i, p in enumerate(POLICIES):
        g = df[df.policy == p].groupby("threads").makespan_ms
        med, q1, q3 = g.median(), g.quantile(0.25), g.quantile(0.75)
        xs = [t_i + (i - 1.5) * width for t_i in range(len(threads))]
        ax.bar(xs, med[threads], width * 0.92, color=COLOR[p], label=LABEL[p])
        ax.errorbar(xs, med[threads], yerr=[med[threads] - q1[threads], q3[threads] - med[threads]],
                    fmt="none", ecolor=INK2, elinewidth=1, capsize=3)
    ax.set_xticks(range(len(threads))); ax.set_xticklabels([f"{t} thread{'s' if t > 1 else ''}" for t in threads])
    ax.set_title(title, color=INK, fontsize=12, loc="left")
    ax.grid(True, axis="y", color=GRID); ax.set_axisbelow(True)
axes[0].set_ylabel("Makespan, median of 7 trials (ms)")
axes[0].legend(frameon=False, loc="upper right", fontsize=9)
fig.suptitle("Real runs (bars = median, whiskers = interquartile range)", x=0.01, ha="left", color=INK, fontsize=14, weight="bold")
fig.tight_layout()
fig.savefig("images/real_runs.png", dpi=150)

# 3. Prediction quality on the unseen evaluation tasks
fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
for ax, (w, title) in zip(axes, WORKLOADS):
    df = pd.read_csv(f"data/{w}_eval_scheduled.csv")
    m = json.load(open(f"results/{w}_model_metrics.json"))
    for op, c in zip(["CPU", "IO", "Mixed"], ["#257de0", "#f47230", "#00b894"]):
        d = df[df.op_type == op]
        ax.scatter(d.profiled_runtime_ms, d.predicted_runtime_ms, s=18, color=c, alpha=0.8, label=op, edgecolors="white", linewidths=0.5)
    hi = max(df.profiled_runtime_ms.max(), df.predicted_runtime_ms.max()) * 1.05
    ax.plot([0, hi], [0, hi], color=INK2, lw=1, ls="--")
    ax.set_title(f"{title}\nR² {m['eval_r2']:.2f} · rank corr. {m['eval_spearman_rank']:.2f} · MAE {m['eval_mae_ms']:.2f} ms",
                 color=INK, fontsize=11, loc="left")
    ax.set_xlabel("Measured runtime (ms)"); ax.grid(True, color=GRID); ax.set_axisbelow(True)
axes[0].set_ylabel("Predicted runtime (ms)")
axes[0].legend(frameon=False, title="Task type")
fig.tight_layout()
fig.savefig("images/prediction_quality.png", dpi=150)
print("charts -> images/")
