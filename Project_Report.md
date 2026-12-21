# Technical Report: ML-Guided Parallel Task Scheduling on a Multi-Core CPU

**Author:** Adarsh Balaji
**Domain:** Systems, multi-core scheduling, applied machine learning
**Revision:** 2 (December 2026). This revision fixes the first version's method and replaces all of its results; see §8.

---

## Abstract

This project asks when a machine-learning runtime predictor makes task scheduling better on a multi-core CPU. A Random Forest predicts each task's runtime from its features, and the scheduler dispatches the longest predicted task first (LPT). The approach is compared against FIFO, a random order, and an *oracle* LPT that knows the true runtimes. Tasks perform real CPU and disk work. The model is trained and evaluated on separate task sets. Results come from two sources: real multi-threaded runs (7 trials per policy, policy order rotated) and a noise-free list-scheduling simulation of 1–32 workers driven by the measured runtimes.

The model ranks unseen tasks almost perfectly (Spearman ρ = 0.98–0.99), and in simulation ML-LPT is effectively as good as the oracle. Whether that matters depends on the workload. When many short tasks share the workers, every order is within 5% of optimal up to 8 workers. When a few long tasks dominate, order decides the makespan: on 2 real threads ML-LPT finished in 847 ms, FIFO in 873 ms and Random in 990 ms. In simulation, FIFO is 10% above the lower bound at 2 workers and 36% above at 4, while ML is 4% and 26% above, matching the oracle.

---

## 1. Motivation

A pool of worker threads that pulls tasks from a queue finishes no sooner than its unluckiest worker. If a long task is dispatched near the end, the other workers sit idle while it runs. The LPT rule (dispatch the longest tasks first) is a classic fix: Graham (1969) showed it stays within 4/3 of optimal on identical machines. LPT, though, needs to know the runtimes in advance, and that is where a learned predictor comes in.

Two questions follow:

1. Can a simple model predict runtimes well enough for LPT to work?
2. Under which workload and core-count conditions does the ordering change the makespan enough to matter?

---

## 2. System design

### 2.1 Workloads

Each task is one of three types and does real work:

| Type | Work | Cost grows with |
|---|---|---|
| **CPU** | Dense integer matrix multiply, `input_size × input_size` | `input_size³` |
| **IO** | Writes `input_size × 1000` lines to a temporary file, then deletes it | `input_size` |
| **Mixed** | CPU and IO at half size each | both |

Each task's random matrix is seeded by its ID, so a task does exactly the same work on every run.

Three workloads probe different regimes:

| Workload | Eval tasks | `input_size` distribution | Regime |
|---|---|---|---|
| Uniform | 300 | 50–200 | many short tasks |
| Heavy tail | 300 | 90% are 50–150, 10% are 250–450 | many tasks, a few larger ones |
| Stragglers | 60 | 85% are 100–250, 15% are 800–1200 | few tasks, a handful dominate |

### 2.2 Policies

| Policy | Dispatch order |
|---|---|
| FIFO | arrival order |
| Random | seeded shuffle |
| **ML-LPT** | descending *predicted* runtime |
| Oracle-LPT | descending *measured* runtime (the best order any runtime predictor could produce) |

All policies use the same fixed-size Java `ExecutorService`. Its queue is FIFO, so the policy is exactly the order in which tasks are submitted. Sorting 300 predictions takes microseconds, and inference runs ahead of time, so the ML policy adds no meaningful scheduling overhead.

---

## 3. Runtime prediction

**Labels.** `ProfileTasks` runs every task alone on one thread after a JVM warm-up pass and records the median of 3 runs.

**Model.** A Random Forest regressor (200 trees) with features `input_size`, `input_size³` (the matrix-multiply cost) and one-hot `op_type`.

**Protocol.** For each workload, the model is trained on a separate **train** set (300, 300 and 200 tasks) and scored on the **evaluation** tasks, which come from a different random seed and are the only tasks that get scheduled. The original version trained and predicted on the same tasks; this protocol removes that leakage.

| Workload | CV R² (train) | Eval R² | Eval MAE | Eval rank corr. (Spearman) |
|---|---|---|---|---|
| Uniform | 0.97 | 0.95 | 0.12 ms | 0.98 |
| Heavy tail | 0.97 | 0.96 | 0.17 ms | 0.99 |
| Stragglers | 0.94 | 0.97 | 3.9 ms | 0.99 |

LPT only needs the *order* of the runtimes, so rank correlation is the metric that matters, and it is close to 1 in every workload. The largest errors are in the stragglers set, where a few 250–350 ms tasks are off by about 20%. Those errors don't change which tasks count as long.

---

## 4. Experimental method

### 4.1 Real runs

- **Hardware:** a 2-core Intel Xeon @ 2.30 GHz, OpenJDK 21. Only thread counts up to the number of cores are reported, because extra threads just time-share a core.
- **Warm-up:** one untimed run before measurement.
- **Trials:** 7 per policy and thread count. The order of the four policies rotates each trial, so no policy consistently gets a warmer JVM or a quieter machine.
- **Metric:** makespan, from the first submission to the last completion, measured with `System.nanoTime()`. Results are reported as median and interquartile range.
- **Noise floor:** at 1 thread, order cannot change the total work, so the spread between policies there (about ±3%) shows the measurement noise.

### 4.2 Simulation

`simulate_makespan.py` replays each policy's order on *m* identical workers. Each worker takes the next task as soon as it is free, which is exactly what the thread pool does. Task durations are the measured runtimes. This removes OS noise and covers worker counts beyond the 2 physical cores. Each makespan is compared against the standard lower bound

  **LB(m) = max(total work / m, longest task)**.

Random's simulated value is the mean of 200 shuffles.

---

## 5. Results

### 5.1 Simulation: makespan above the lower bound

| Workers | Uniform: FIFO | Uniform: ML | Heavy tail: FIFO | Heavy tail: Random | Heavy tail: ML | Stragglers: FIFO | Stragglers: Random | Stragglers: ML / Oracle |
|---|---|---|---|---|---|---|---|---|
| 2 | +0.0% | +0.0% | +0.2% | +0.3% | +0.0% | +10.4% | +11.9% | **+4.1% / +4.2%** |
| 4 | +0.8% | +0.0% | +0.7% | +1.6% | +0.0% | +35.8% | +41.3% | **+25.7% / +25.7%** |
| 8 | +2.6% | +0.1% | +2.1% | +4.8% | +0.0% | +1.3% | +5.3% | +0.0% / +0.0% |
| 16 | +7.8% | +0.2% | +6.0% | +13.5% | +0.1% | +0.5% | +1.3% | +0.0% / +0.0% |
| 32 | +15.4% | +4.5% | +16.3% | +33.3% | +0.2% | +0.0% | +0.3% | +0.0% / +0.0% |

![Simulated makespan](images/simulated_makespan.png)

### 5.2 Real runs (median of 7, 2-core machine)

| Workload | Threads | FIFO | Random | ML-LPT | Oracle-LPT |
|---|---|---|---|---|---|
| Uniform | 2 | 223.9 ms | 212.9 ms | 215.5 ms | 220.8 ms |
| Heavy tail | 2 | 298.4 ms | 294.3 ms | **278.7 ms** | 290.4 ms |
| Stragglers | 2 | 873.0 ms | 989.9 ms | **847.4 ms** | 801.3 ms |

![Real runs](images/real_runs.png)

![Prediction quality](images/prediction_quality.png)

---

## 6. Analysis

**1. ML-LPT effectively matches the oracle.** In simulation, ML is within 0.1 percentage points of the oracle at every point except uniform at 32 workers (+4.5% against +0.5%). There, the tasks are so evenly sized that small prediction errors reshuffle the last few dispatches. A better model would add almost nothing elsewhere: most of the benefit comes from getting the rough order right.

**2. Ordering only matters when tasks per worker are few and uneven.** The penalty for a bad order is about one long task running alone at the end, so it is significant only when that task is large compared with *total work / workers*.
- *Many short tasks with few workers* (uniform and heavy tail, 2–8 workers): each worker gets dozens of small tasks that even out. FIFO stays within 3% of optimal. On real hardware the differences between policies are about the size of the 1-thread noise floor. Heavy tail at 2 threads favoured ML by 7%, which is just beyond that noise.
- *Few dominant tasks* (stragglers): 9 tasks hold most of the work. Dispatching them late, as FIFO and Random often do, leaves workers idle. On real hardware Random was 17% slower than ML and FIFO 3% slower; in simulation FIFO is 10–36% above the bound at 2–4 workers.

**3. The benefit grows with the number of workers.** In the 300-task workloads, the FIFO and Random gaps widen steadily from 8 to 32 workers (up to +16% and +33%), while ML stays within 0.2–4.5% of optimal. More cores make good ordering more valuable, until there are so many workers that every task starts at once (stragglers at 8 or more workers, where all policies converge).

**4. Some imbalance can't be fixed by ordering.** Stragglers at 4 workers is 26% above the lower bound even for the oracle. Nine long tasks can't be split evenly across four workers, so the gap comes from the task set itself and no schedule can remove it. That simple bound can't be reached; a tighter bound would narrow the gap, but no order would.

---

## 7. Conclusions

- A cheap model predicts task runtimes well enough for scheduling: what matters is getting the ranking right (ρ ≈ 0.99), and millisecond precision isn't needed.
- ML-guided ordering pays off when a few tasks dominate the work or when there are many workers compared with tasks. With many small, similar tasks, FIFO is already near-optimal and prediction adds nothing.
- ML scheduling does not degrade at high parallelism in this setup. The overhead is a sort that takes microseconds, and the benefit grows with worker count until every task starts at once.

**Limitations.** The real runs used a 2-core machine, so higher thread counts rely on the simulation. The simulation assumes task runtimes don't change under contention, while real shared caches and disk queues add interference. The tasks are synthetic.

**Future work.** Rerun the real-hardware experiments on 8–32 core machines. Add contention-aware features. Test online arrival, where tasks show up over time instead of all at once, and work-stealing pools.

---

## 8. Corrections to revision 1

Revision 1 reported ML speed-ups of 10–20% at 2–4 threads and a 28% *slowdown* at 16 threads, which it attributed to ML overhead. Those results don't hold:

1. `TaskLoader` set every task's predicted runtime to 0, so the "ML" policy was a stable sort of identical keys, which is the same order as FIFO. The measured differences between "ML" and FIFO came from run order and noise.
2. FIFO always ran first in each round, while the JVM was still compiling hot code, so it absorbed the warm-up cost.
3. Each configuration ran once, the model predicted the tasks it was trained on, and there was no oracle or lower bound to judge against.

Revision 2 fixes all three (§3–4) and replaces every result in this report.
