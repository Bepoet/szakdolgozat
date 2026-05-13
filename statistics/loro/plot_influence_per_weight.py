#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


if len(sys.argv) != 2:
    print("Használat:")
    print("  python loro/plot_influence_per_weight.py chess/chess_olympiad_2024")
    sys.exit(1)


dataset = Path(sys.argv[1])
loro_dir = dataset / "leave_one_round_out"

csv_path = loro_dir / "round_influence_by_weight.csv"

if not csv_path.exists():
    raise FileNotFoundError(f"Nincs ilyen fájl: {csv_path}")

df = pd.read_csv(csv_path)

required_cols = {"weight", "round", "influence_mean"}
missing = required_cols - set(df.columns)

if missing:
    raise ValueError(f"Hiányzó oszlop(ok): {missing}")

plt.figure(figsize=(10, 6))

for weight, g in df.groupby("weight"):
    g = g.sort_values("round")

    plt.plot(
        g["round"],
        g["influence_mean"],
        marker="o",
        linewidth=2,
        label=f"Weight {weight}",
    )

plt.xlabel("Kihagyott forduló")
plt.ylabel("Influence score")
plt.title(f"Round influence súlyozásonként — {dataset.name}")
plt.xticks(sorted(df["round"].unique()))
plt.grid(True, alpha=0.3)
plt.legend(title="Súlyozás")
plt.tight_layout()

out_path = loro_dir / "round_influence_per_weight.png"
plt.savefig(out_path, dpi=200)
plt.close()

print(f"Kész: {out_path}")