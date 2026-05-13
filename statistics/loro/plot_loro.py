#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


WEIGHTS = ["A", "B", "C", "D"]


def load_loro_csv(path: Path, year_label: str, weight: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    loro_cols = [c for c in df.columns if c.startswith("without_r")]

    if "full" not in df.columns or "team" not in df.columns:
        raise ValueError(f"Hibás CSV formátum: {path}")

    if not loro_cols:
        raise ValueError(f"Nincsenek without_r oszlopok: {path}")

    for col in ["full"] + loro_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["year"] = year_label
    df["weight"] = weight
    df["mean_abs_dev"] = df[loro_cols].sub(df["full"], axis=0).abs().mean(axis=1)
    df["max_abs_dev"] = df[loro_cols].sub(df["full"], axis=0).abs().max(axis=1)
    df["std_rank"] = df[loro_cols].std(axis=1)
    df["min_loro_rank"] = df[loro_cols].min(axis=1)
    df["max_loro_rank"] = df[loro_cols].max(axis=1)
    df["rank_range"] = df["max_loro_rank"] - df["min_loro_rank"]

    return df


def load_all(datasets):
    frames = []

    for dataset in datasets:
        dataset_path = Path(dataset)
        year_label = dataset_path.name.replace("chess_olympiad_", "")
        loro_dir = dataset_path / "leave_one_round_out"

        for weight in WEIGHTS:
            csv_path = loro_dir / f"loro_all_in_one_{weight}.csv"

            if not csv_path.exists():
                print(f"FIGYELEM: hiányzó fájl: {csv_path}")
                continue

            frames.append(load_loro_csv(csv_path, year_label, weight))

    if not frames:
        raise FileNotFoundError("Nem találtam egyetlen loro_all_in_one_A/B/C/D.csv fájlt sem.")

    return pd.concat(frames, ignore_index=True)


def plot_stability_vs_rank(df, out_dir):
    for (year, weight), g in df.groupby(["year", "weight"]):
        plt.figure(figsize=(10, 6))
        plt.scatter(g["full"], g["mean_abs_dev"], alpha=0.75)
        plt.xlabel("Full rank")
        plt.ylabel("Átlagos abszolút LORO eltérés")
        plt.title(f"Stabilitás vs. helyezés — {year}, weight {weight}")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_dir / f"stability_vs_rank_{year}_{weight}.png", dpi=200)
        plt.close()


def plot_weight_boxplots(df, out_dir):
    for year, g in df.groupby("year"):
        data = [
            g[g["weight"] == w]["mean_abs_dev"].dropna()
            for w in WEIGHTS
            if not g[g["weight"] == w].empty
        ]
        labels = [
            w for w in WEIGHTS
            if not g[g["weight"] == w].empty
        ]

        plt.figure(figsize=(8, 6))
        plt.boxplot(data, labels=labels)
        plt.xlabel("Súlyozás")
        plt.ylabel("Átlagos abszolút LORO eltérés")
        plt.title(f"Súlyozások stabilitása — {year}")
        plt.grid(True, axis="y", alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_dir / f"weight_boxplot_{year}.png", dpi=200)
        plt.close()


def plot_round_impact(df, out_dir):
    for (year, weight), g in df.groupby(["year", "weight"]):
        loro_cols = [c for c in g.columns if c.startswith("without_r")]

        impacts = {}
        for col in loro_cols:
            impacts[col] = (g[col] - g["full"]).abs().mean()

        impact_df = pd.DataFrame({
            "round": list(impacts.keys()),
            "mean_abs_dev": list(impacts.values())
        })

        plt.figure(figsize=(10, 6))
        plt.bar(impact_df["round"], impact_df["mean_abs_dev"])
        plt.xlabel("Kihagyott forduló")
        plt.ylabel("Átlagos abszolút rangeltérés")
        plt.title(f"Fordulók hatása — {year}, weight {weight}")
        plt.xticks(rotation=45)
        plt.grid(True, axis="y", alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_dir / f"round_impact_{year}_{weight}.png", dpi=200)
        plt.close()


def plot_top_team_heatmap(df, out_dir, top_n=30):
    for (year, weight), g in df.groupby(["year", "weight"]):
        loro_cols = [c for c in g.columns if c.startswith("without_r")]

        top = g.sort_values("full").head(top_n).copy()
        delta = top[loro_cols].sub(top["full"], axis=0)
        delta.index = top["team"]

        plt.figure(figsize=(12, max(6, top_n * 0.3)))
        plt.imshow(delta, aspect="auto")
        plt.colorbar(label="Rangváltozás: without_r - full")
        plt.yticks(range(len(delta.index)), delta.index)
        plt.xticks(range(len(loro_cols)), loro_cols, rotation=45)
        plt.title(f"Top {top_n} LORO rangváltozás heatmap — {year}, weight {weight}")
        plt.tight_layout()
        plt.savefig(out_dir / f"heatmap_top{top_n}_{year}_{weight}.png", dpi=200)
        plt.close()


def plot_rank_lines(df, out_dir, top_n=20):
    for (year, weight), g in df.groupby(["year", "weight"]):
        loro_cols = [c for c in g.columns if c.startswith("without_r")]
        rank_cols = ["full"] + loro_cols

        top = g.sort_values("full").head(top_n).copy()

        plt.figure(figsize=(12, 7))

        for _, row in top.iterrows():
            values = [row[c] for c in rank_cols]
            plt.plot(rank_cols, values, marker="o", linewidth=1, alpha=0.8)

        plt.gca().invert_yaxis()
        plt.xlabel("Eset")
        plt.ylabel("Helyezés")
        plt.title(f"Top {top_n} rangstabilitás — {year}, weight {weight}")
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_dir / f"rank_lines_top{top_n}_{year}_{weight}.png", dpi=200)
        plt.close()


def create_summary_tables(df, out_dir):
    summary = (
        df.groupby(["year", "weight"])
        .agg(
            avg_mean_abs_dev=("mean_abs_dev", "mean"),
            median_mean_abs_dev=("mean_abs_dev", "median"),
            max_abs_dev=("max_abs_dev", "max"),
            avg_rank_range=("rank_range", "mean"),
            max_rank_range=("rank_range", "max"),
            teams=("team", "count"),
        )
        .reset_index()
    )

    summary.to_csv(out_dir / "loro_summary_by_year_weight.csv", index=False)

    top_movers = (
        df.sort_values(["year", "weight", "max_abs_dev"], ascending=[True, True, False])
        .groupby(["year", "weight"])
        .head(20)
        [["year", "weight", "team", "full", "mean_abs_dev", "max_abs_dev", "rank_range"]]
    )

    top_movers.to_csv(out_dir / "top_movers_by_year_weight.csv", index=False)

    return summary, top_movers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "datasets",
        nargs="+",
        help="Dataset mappák, pl. chess/chess_olympiad_2022 chess/chess_olympiad_2024"
    )
    parser.add_argument(
        "--out",
        default="loro_plots",
        help="Kimeneti mappa"
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=30,
        help="Hány top csapatot rajzoljon a heatmap/line plot ábrákon"
    )

    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = load_all(args.datasets)

    df.to_csv(out_dir / "loro_all_metrics_long.csv", index=False)

    summary, top_movers = create_summary_tables(df, out_dir)

    plot_stability_vs_rank(df, out_dir)
    plot_weight_boxplots(df, out_dir)
    plot_round_impact(df, out_dir)
    plot_top_team_heatmap(df, out_dir, top_n=args.top_n)
    plot_rank_lines(df, out_dir, top_n=min(args.top_n, 20))

    print("\nKész.")
    print(f"Ábrák és táblák itt: {out_dir}")
    print("\nÖsszefoglaló:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()