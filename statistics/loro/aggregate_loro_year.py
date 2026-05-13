#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path
import pandas as pd

WEIGHTS = ["A", "B", "C", "D"]

if len(sys.argv) != 2:
    print("Használat:")
    print("  python aggregate_loro_year.py chess/chess_olympiad_2024")
    sys.exit(1)

dataset = Path(sys.argv[1])
loro_dir = dataset / "leave_one_round_out"

dfs = []

for w in WEIGHTS:
    path = loro_dir / f"loro_all_in_one_{w}.csv"

    if not path.exists():
        raise FileNotFoundError(f"Hiányzó fájl: {path}")

    df = pd.read_csv(path)

    loro_cols = [c for c in df.columns if c.startswith("without_r")]

    df["mean_abs_dev"] = (
        df[loro_cols]
        .sub(df["full"], axis=0)
        .abs()
        .mean(axis=1)
    )

    df = df[["team", "full", "mean_abs_dev"]].copy()
    df["weight"] = w

    dfs.append(df)

all_df = pd.concat(dfs, ignore_index=True)

agg = (
    all_df.groupby("team")
    .agg(
        full_agg=("full", "mean"),
        stability_agg=("mean_abs_dev", "mean"),
        stability_std=("mean_abs_dev", "std"),
        full_min=("full", "min"),
        full_max=("full", "max"),
    )
    .reset_index()
)

agg["rank_weight_range"] = agg["full_max"] - agg["full_min"]

out_path = loro_dir / "loro_aggregated_weights.csv"
agg.to_csv(out_path, index=False)

print(f"Kész: {out_path}")
print(agg.head(20))