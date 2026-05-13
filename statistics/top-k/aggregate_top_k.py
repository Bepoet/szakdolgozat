#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
import pandas as pd


INPUT = Path("statistics/top_k/results/top_k_results.csv")
OUTPUT_DIR = Path("statistics/top_k/tables")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fmt_ratio(x):
    if pd.isna(x):
        return "N/A"
    return f"{x:.3f}"


def compute_yearly_overlap(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("year")[[
            "top5_overlap_ratio",
            "top10_overlap_ratio",
            "top20pct_overlap_ratio",
        ]]
        .mean()
        .reset_index()
    )


def weighted_near_miss_ratio(group: pd.DataFrame, miss_col: str, near_col: str):
    missed = group[miss_col].sum()
    near = group[near_col].sum()

    if missed == 0:
        return None

    return near / missed


def compute_yearly_proximity(df: pd.DataFrame) -> pd.DataFrame:
    rows = []

    for year, group in df.groupby("year"):
        rows.append({
            "year": year,

            "top5_missed": int(group["top5_missed"].sum()),
            "top5_near_miss": int(group["top5_near_miss"].sum()),
            "top5_near_miss_ratio": weighted_near_miss_ratio(
                group, "top5_missed", "top5_near_miss"
            ),

            "top10_missed": int(group["top10_missed"].sum()),
            "top10_near_miss": int(group["top10_near_miss"].sum()),
            "top10_near_miss_ratio": weighted_near_miss_ratio(
                group, "top10_missed", "top10_near_miss"
            ),

            "top20pct_missed": int(group["top20pct_missed"].sum()),
            "top20pct_near_miss": int(group["top20pct_near_miss"].sum()),
            "top20pct_near_miss_ratio": weighted_near_miss_ratio(
                group, "top20pct_missed", "top20pct_near_miss"
            ),
        })

    return pd.DataFrame(rows)


def latex_overlap_table(df: pd.DataFrame) -> str:
    lines = []

    lines.append(r"\begin{table}[h!]")
    lines.append(r"\centering")
    lines.append(r"\caption{Top-$k$ egyezési arányok évenként}")
    lines.append(r"\label{tab:topk_overlap_yearly}")
    lines.append(r"\begin{tabular}{lccc}")
    lines.append(r"\hline")
    lines.append(r"Év & Top 5 & Top 10 & Top 20\% \\")
    lines.append(r"\hline")

    for _, row in df.iterrows():
        lines.append(
            f"{int(row['year'])} & "
            f"{fmt_ratio(row['top5_overlap_ratio'])} & "
            f"{fmt_ratio(row['top10_overlap_ratio'])} & "
            f"{fmt_ratio(row['top20pct_overlap_ratio'])} \\\\"
        )

    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")

    return "\n".join(lines)


def latex_proximity_table(df: pd.DataFrame) -> str:
    lines = []

    lines.append(r"\begin{table}[h!]")
    lines.append(r"\centering")
    lines.append(r"\caption{Top-$k$ hibák közelsége kibővített tartományokban évenként}")
    lines.append(r"\label{tab:topk_proximity_yearly}")
    lines.append(r"\begin{tabular}{lccc}")
    lines.append(r"\hline")
    lines.append(r"Év & Top 5 $\rightarrow$ Top 7 & Top 10 $\rightarrow$ Top 15 & Top 20\% $\rightarrow$ Top 30\% \\")
    lines.append(r"\hline")

    for _, row in df.iterrows():
        lines.append(
            f"{int(row['year'])} & "
            f"{fmt_ratio(row['top5_near_miss_ratio'])} & "
            f"{fmt_ratio(row['top10_near_miss_ratio'])} & "
            f"{fmt_ratio(row['top20pct_near_miss_ratio'])} \\\\"
        )

    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")

    return "\n".join(lines)


def latex_proximity_counts_table(df: pd.DataFrame) -> str:
    lines = []

    lines.append(r"\begin{table}[h!]")
    lines.append(r"\centering")
    lines.append(r"\caption{Top-$k$ hibák és közeli hibák darabszáma évenként}")
    lines.append(r"\label{tab:topk_proximity_counts_yearly}")
    lines.append(r"\begin{tabular}{lccc}")
    lines.append(r"\hline")
    lines.append(r"Év & Top 5 & Top 10 & Top 20\% \\")
    lines.append(r"\hline")

    for _, row in df.iterrows():
        lines.append(
            f"{int(row['year'])} & "
            f"{int(row['top5_near_miss'])}/{int(row['top5_missed'])} & "
            f"{int(row['top10_near_miss'])}/{int(row['top10_missed'])} & "
            f"{int(row['top20pct_near_miss'])}/{int(row['top20pct_missed'])} \\\\"
        )

    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")

    return "\n".join(lines)


def main():
    df = pd.read_csv(INPUT)

    yearly_overlap = compute_yearly_overlap(df)
    yearly_proximity = compute_yearly_proximity(df)

    overlap_tex = latex_overlap_table(yearly_overlap)
    proximity_tex = latex_proximity_table(yearly_proximity)
    proximity_counts_tex = latex_proximity_counts_table(yearly_proximity)

    (OUTPUT_DIR / "topk_overlap_yearly.tex").write_text(overlap_tex, encoding="utf-8")
    (OUTPUT_DIR / "topk_proximity_yearly.tex").write_text(proximity_tex, encoding="utf-8")
    (OUTPUT_DIR / "topk_proximity_counts_yearly.tex").write_text(
        proximity_counts_tex, encoding="utf-8"
    )

    print("Kész LaTeX táblák:")
    print(OUTPUT_DIR / "topk_overlap_yearly.tex")
    print(OUTPUT_DIR / "topk_proximity_yearly.tex")
    print(OUTPUT_DIR / "topk_proximity_counts_yearly.tex")


if __name__ == "__main__":
    main()