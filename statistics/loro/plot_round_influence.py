#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


if len(sys.argv) < 2:
    print("Használat:")
    print("  python loro/plot_round_influence.py chess/chess_olympiad_2022 chess/chess_olympiad_2024 ...")
    sys.exit(1)


datasets = sys.argv[1:]
frames = []

out_dir = Path("round_influence_plots")
out_dir.mkdir(exist_ok=True)


for ds in datasets:
    ds_path = Path(ds)
    year = ds_path.name.replace("chess_olympiad_", "")
    csv_path = ds_path / "leave_one_round_out" / "round_influence_aggregated.csv"

    if not csv_path.exists():
        print(f"FIGYELEM: hiányzó fájl: {csv_path}")
        continue

    df = pd.read_csv(csv_path)
    df["year"] = year
    frames.append(df)

    # külön ábra az adott évre
    plt.figure(figsize=(9, 5))
    plt.plot(
        df["round"],
        df["influence_mean_agg"],
        marker="o",
        linewidth=2,
    )

    plt.xlabel("Kihagyott forduló")
    plt.ylabel("Aggregált influence score")
    plt.title(f"Round influence — {year}")
    plt.xticks(df["round"])
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    out_path = out_dir / f"round_influence_{year}.png"
    plt.savefig(out_path, dpi=200)
    plt.close()

    print(f"Kész: {out_path}")


if not frames:
    raise FileNotFoundError("Nem találtam egyetlen round_influence_aggregated.csv fájlt sem.")


all_df = pd.concat(frames, ignore_index=True)

# közös ábra
plt.figure(figsize=(11, 6))

for year, g in all_df.groupby("year"):
    g = g.sort_values("round")
    plt.plot(
        g["round"],
        g["influence_mean_agg"],
        marker="o",
        linewidth=2,
        label=year,
    )

plt.xlabel("Kihagyott forduló")
plt.ylabel("Aggregált influence score")
plt.title("Round influence — összes év")
plt.grid(True, alpha=0.3)
plt.legend(title="Év")
plt.tight_layout()

out_path = out_dir / "round_influence_all_years.png"
plt.savefig(out_path, dpi=200)
plt.close()

print(f"Kész: {out_path}")