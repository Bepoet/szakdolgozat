#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Plot graph-structure results from graph_missing_results.csv.

Recommended location:
    statistics/graph/plot_graph_missing_data.py

Run from project root:
    python statistics/graph/plot_graph_missing_data.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


INPUT = Path("statistics/graph/results/graph_missing_results.csv")
OUTPUT_DIR = Path("statistics/graph/plots")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["removal_ratio"])
        .agg(
            avg_degree_mean=("avg_degree", "mean"),
            avg_degree_std=("avg_degree", "std"),
            n_components_mean=("n_components", "mean"),
            largest_component_ratio_mean=("largest_component_ratio", "mean"),
            disconnected_rate=("is_connected", lambda x: 1.0 - x.mean()),
        )
        .reset_index()
    )


def plot_avg_degree(agg: pd.DataFrame) -> None:
    plt.figure(figsize=(7, 4.5))
    plt.plot(agg["removal_ratio"], agg["avg_degree_mean"], marker="o")
    plt.xlabel("Eltávolított mérkőzések aránya")
    plt.ylabel("Átlagos fokszám")
    plt.title("Az összehasonlítási gráf átlagos fokszáma hiányzó adatok mellett")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "graph_avg_degree_vs_missing.png", dpi=300)
    plt.close()


def plot_components(agg: pd.DataFrame) -> None:
    plt.figure(figsize=(7, 4.5))
    plt.plot(agg["removal_ratio"], agg["n_components_mean"], marker="o")
    plt.xlabel("Eltávolított mérkőzések aránya")
    plt.ylabel("Komponensek átlagos száma")
    plt.title("Az összefüggő komponensek számának változása")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "graph_components_vs_missing.png", dpi=300)
    plt.close()


def plot_failure_vs_degree(agg: pd.DataFrame) -> None:
    plt.figure(figsize=(7, 4.5))
    plt.plot(agg["avg_degree_mean"], agg["disconnected_rate"], marker="o")
    plt.xlabel("Átlagos fokszám")
    plt.ylabel("Összefüggőség elvesztésének aránya")
    plt.title("Az összefüggőség elvesztése az átlagos fokszám függvényében")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "graph_failure_vs_avg_degree.png", dpi=300)
    plt.close()


def main() -> None:
    df = pd.read_csv(INPUT)
    agg = aggregate(df)

    plot_avg_degree(agg)
    plot_components(agg)
    plot_failure_vs_degree(agg)

    out_csv = OUTPUT_DIR / "graph_missing_aggregated.csv"
    agg.to_csv(out_csv, index=False)

    print("Saved plots to:")
    print(OUTPUT_DIR / "graph_avg_degree_vs_missing.png")
    print(OUTPUT_DIR / "graph_components_vs_missing.png")
    print(OUTPUT_DIR / "graph_failure_vs_avg_degree.png")
    print(f"Saved aggregate CSV: {out_csv}")


if __name__ == "__main__":
    main()
