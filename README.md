<div align="center">

<img src="assets/banner.svg" alt="ML Parallel Task Scheduler" width="100%"/>

![Java](https://img.shields.io/badge/Java-21-e76f00?style=flat-square&logo=openjdk&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-Random%20Forest-f7931e?style=flat-square&logo=scikitlearn&logoColor=white)

</div>

A machine-learning model predicts how long each task will take, and the scheduler dispatches the **longest predicted tasks first** (the classic LPT rule). The question:

> **When does ML-guided ordering beat simple FIFO on a multi-core CPU, and when is it wasted effort?**

Every task does real work: matrix multiplication, file writes, or both. There are no `sleep()` calls. The model is always scored on tasks it never saw in training, and ML is compared against an **oracle** that knows the true runtimes. That oracle is the best result any runtime predictor could achieve.

## Key findings

| | |
|---|---|
| 🎯 **The ML predictions are good enough** | Rank correlation with the true runtimes is 0.98–0.99 on unseen tasks. In simulation, ML ordering matches the oracle almost exactly (within 0.1% everywhere except 32 workers on the uniform workload). |
| ⏱️ **Ordering matters only when a few long tasks dominate** | With 60 tasks, 15% of them very long, on 2 real threads: ML finishes in **847 ms**, versus 873 ms for FIFO and **990 ms for Random** (14% slower). In simulation, FIFO lands 10% above the theoretical best at 2 workers and 36% above it at 4. |
| 🫧 **With many short tasks, any order is fine** | With 300 tasks of about 1–2 ms on up to 8 workers, every policy finishes within 5% of optimal, and the real-run differences are mostly noise. |
| 📈 **The benefit grows with the number of workers** | As tasks per worker shrink, a long task dispatched late leaves the other workers idle. On the 300-task workloads at 32 workers, FIFO is 15–16% above optimal and ML is 0.2–4.5% above. |

## Results

**Simulation.** Each policy is replayed with the measured task runtimes on 1–32 identical workers, with no OS noise. The y-axis shows how far each makespan is above the theoretical lower bound, `max(total work / workers, longest task)`. ML and Oracle overlap almost everywhere.

<img src="images/simulated_makespan.png" alt="Simulated makespan above the lower bound for each policy and workload" width="100%"/>

**Real runs** on a 2-core machine, 7 trials per policy with the policy order rotated each trial. At 1 thread, order can't change the total work, so the spread between bars there shows the noise level (about ±3%).

<img src="images/real_runs.png" alt="Measured makespan for each policy at 1 and 2 threads" width="100%"/>

**Prediction quality** on the unseen evaluation tasks:

<img src="images/prediction_quality.png" alt="Predicted versus measured runtime for each workload" width="100%"/>

The full analysis is in **[Project_Report.md](Project_Report.md)**.

## How it works

```mermaid
flowchart LR
    G[generate_task_data.py<br/>train + eval task sets] --> P[ProfileTasks.java<br/>measure each task alone]
    P --> M[train_and_predict.py<br/>Random Forest on TRAIN,<br/>predict unseen EVAL]
    M --> E[ExperimentRunner.java<br/>real runs: FIFO · Random ·<br/>ML-LPT · Oracle-LPT]
    M --> S[simulate_makespan.py<br/>1–32 worker simulation]
    E --> C[plot_results.py]
    S --> C
```

| Policy | Dispatch order |
|---|---|
| **FIFO** | Arrival order (baseline) |
| **Random** | Shuffled, with a fixed seed per trial |
| **ML (predicted LPT)** | Longest *predicted* runtime first |
| **Oracle LPT** | Longest *measured* runtime first (the upper bound for any predictor) |

| Workload | Tasks | Sizes |
|---|---|---|
| Uniform | 300 | `input_size` 50–200 |
| Heavy tail | 300 | 90% are 50–150, 10% are 250–450 |
| Stragglers | 60 | 85% are 100–250, 15% are 800–1200 |

## Run it

```bash
pip install pandas scikit-learn scipy matplotlib
./run_all.sh                    # about 3 min on a laptop
THREADS="1 2 4 8" ./run_all.sh  # choose the thread counts for the real runs
```

Real runs only make sense up to the number of cores on your machine. Above that, threads just time-share a core, and the charts leave those runs out automatically.

## Project structure

```
ml_parallel_scheduler/
├── src/
│   ├── Task.java              # CPU / IO / Mixed work, timed with nanoTime
│   ├── TaskLoader.java        # CSV loader (reads predictions and profiled runtimes)
│   ├── Scheduler.java         # thread pool + dispatch-order policies
│   ├── ProfileTasks.java      # measures each task in isolation
│   └── ExperimentRunner.java  # warm-up, 7 trials, rotated policy order
├── ml/
│   ├── train_and_predict.py   # Random Forest, scored on unseen tasks
│   ├── simulate_makespan.py   # deterministic list-scheduling simulator
│   └── plot_results.py
├── generate_task_data.py
├── run_all.sh
├── data/                      # task sets, profiles, predictions
├── results/                   # raw trial data, simulation output, model metrics
├── images/
└── Project_Report.md
```

<details>
<summary><b>Changelog: what was fixed from the first version</b></summary>

- **The predictions were never used.** `TaskLoader` set every predicted runtime to 0, so the "ML" order was just FIFO order with a stable sort. It now reads the prediction column.
- **Data leakage.** The model used to predict runtimes for the same tasks it was trained on. It now trains on a separate task set and is scored on unseen tasks.
- **Unfair timing.** FIFO always ran first, while the JVM was still cold, so its numbers were inflated. The experiment now does a warm-up run, runs 7 trials, rotates the policy order, and reports the median and interquartile range.
- **No reference point.** Added an oracle (LPT using the true runtimes), the theoretical lower bound, and a noise-free simulation.
- **Timing precision.** Switched from `currentTimeMillis` to `nanoTime`. Tasks are seeded so the work is identical on every run, and per-task logging no longer runs inside the timed region.

</details>
