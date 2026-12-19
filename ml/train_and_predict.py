"""Fit a runtime model on the profiled TRAIN tasks and predict runtimes for the unseen EVAL tasks.

Inputs  data/<w>_train_profiled.csv  (task features + measured runtime)
        data/<w>_eval_profiled.csv   (features + measured runtime, runtime used ONLY for scoring)
Outputs data/<w>_eval_scheduled.csv  (eval tasks + predicted_runtime_ms + profiled_runtime_ms)
        results/<w>_model_metrics.json

Usage: python ml/train_and_predict.py uniform|heavytail|stragglers
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import cross_val_score

workload = sys.argv[1]
train = pd.read_csv(f"data/{workload}_train_profiled.csv")
evalset = pd.read_csv(f"data/{workload}_eval_profiled.csv")


def features(df):
    x = pd.get_dummies(df[["input_size", "op_type"]], columns=["op_type"], dtype=float)
    for c in ("op_type_CPU", "op_type_IO", "op_type_Mixed"):
        if c not in x:
            x[c] = 0.0
    x["input_size_cubed"] = df["input_size"].astype(float) ** 3   # matrix multiply is O(n^3)
    return x[sorted(x.columns)]


X_train, y_train = features(train), train["profiled_runtime_ms"]
X_eval, y_eval = features(evalset), evalset["profiled_runtime_ms"]

model = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
cv_r2 = cross_val_score(model, X_train, y_train, cv=5, scoring="r2")
model.fit(X_train, y_train)
pred = np.clip(model.predict(X_eval), 0, None)

metrics = {
    "workload": workload,
    "train_tasks": len(train),
    "eval_tasks": len(evalset),
    "cv_r2_train_mean": float(cv_r2.mean()),
    "eval_mae_ms": float(mean_absolute_error(y_eval, pred)),
    "eval_r2": float(r2_score(y_eval, pred)),
    "eval_spearman_rank": float(spearmanr(y_eval, pred).statistic),
}
os.makedirs("results", exist_ok=True)
with open(f"results/{workload}_model_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

out = evalset[["task_id", "input_size", "op_type"]].copy()
out["predicted_runtime_ms"] = pred.round(3)
out["profiled_runtime_ms"] = y_eval
out.to_csv(f"data/{workload}_eval_scheduled.csv", index=False)
print(json.dumps(metrics, indent=2))
