#!/usr/bin/env python3
"""
Create a rank-comparison summary CSV from yearly *_clean.csv files.

Input files should contain at least:
  - rank_official
  - one or more computed ranking columns, e.g. rank_A, rank_B, rank_C, rank_D,
    or rank_conservative

Example for Grand Swiss:
  python create_rank_comparison_all_years.py 2019_clean.csv 2021_clean.csv 2023_clean.csv 2025_clean.csv

Example output:
  rank_comparison_all_years.csv
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

try:
    from scipy.stats import kendalltau, spearmanr
except Exception:  # pragma: no cover
    kendalltau = None
    spearmanr = None


def extract_year(path: Path) -> int:
    """Extract the first 4-digit year from the filename."""
    match = re.search(r"(19|20)\d{2}", path.stem)
    if not match:
        raise ValueError(f"Nem található év a fájlnévben: {path.name}")
    return int(match.group(0))


def rank_columns(df: pd.DataFrame, official_col: str) -> list[str]:
    """Return computed rank columns, excluding the official ranking."""
    cols = [c for c in df.columns if c.startswith("rank_") and c != official_col]

    # Keep the common olympiad order if present, otherwise preserve file order.
    preferred = ["rank_A", "rank_B", "rank_C", "rank_D", "rank_conservative"]
    ordered = [c for c in preferred if c in cols]
    ordered += [c for c in cols if c not in ordered]
    return ordered


def weight_name(rank_col: str) -> str:
    """Convert rank_A -> A, rank_conservative -> conservative."""
    return rank_col.removeprefix("rank_")


def fallback_spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman for already-ranked, no-tie rank vectors."""
    d = x - y
    n = len(x)
    return float(1.0 - (6.0 * np.sum(d * d)) / (n * (n * n - 1)))


def fallback_kendall(x: np.ndarray, y: np.ndarray) -> float:
    """Kendall tau-a for no-tie rank vectors."""
    n = len(x)
    concordant = 0
    discordant = 0
    for i in range(n):
        dx = x[i] - x[i + 1 :]
        dy = y[i] - y[i + 1 :]
        signs = dx * dy
        concordant += int(np.sum(signs > 0))
        discordant += int(np.sum(signs < 0))
    denom = n * (n - 1) / 2
    return float((concordant - discordant) / denom) if denom else float("nan")


def top_overlap(official: np.ndarray, computed: np.ndarray, k: int) -> int:
    """Count how many entries are in both top-k sets."""
    off_top = set(np.where(official <= k)[0])
    comp_top = set(np.where(computed <= k)[0])
    return len(off_top & comp_top)


def compare_one(df: pd.DataFrame, year: int, rank_col: str, official_col: str) -> dict:
    """Compute comparison metrics for one computed ranking column."""
    work = df[[official_col, rank_col]].copy()
    work[official_col] = pd.to_numeric(work[official_col], errors="coerce")
    work[rank_col] = pd.to_numeric(work[rank_col], errors="coerce")
    work = work.dropna(subset=[official_col, rank_col])

    official = work[official_col].to_numpy(dtype=float)
    computed = work[rank_col].to_numpy(dtype=float)
    n = len(work)
    if n == 0:
        raise ValueError(f"Nincs érvényes rangadat: year={year}, col={rank_col}")

    diff = computed - official
    abs_diff = np.abs(diff)
    sq_diff = diff * diff

    if kendalltau is not None:
        kendall_value = float(kendalltau(official, computed).statistic)
    else:
        kendall_value = fallback_kendall(official, computed)

    if spearmanr is not None:
        spearman_value = float(spearmanr(official, computed).statistic)
    else:
        spearman_value = fallback_spearman(official, computed)

    footrule_l1 = int(np.sum(abs_diff))
    l2_distance = int(np.sum(sq_diff))
    top20pct_k = int(math.ceil(0.20 * n))

    return {
        "year": year,
        "weight": weight_name(rank_col),
        "llsm_col": rank_col,
        "official_col": official_col,
        "n": n,
        "kendall_tau": kendall_value,
        "spearman_rho": spearman_value,
        "footrule_L1": footrule_l1,
        "footrule_L1_norm": footrule_l1 / (n * n),
        "l2_distance": l2_distance,
        "l2_distance_norm": l2_distance / (n * n * n),
        "mean_abs_diff": float(np.mean(abs_diff)),
        "max_abs_diff": int(np.max(abs_diff)),
        "top5_overlap": top_overlap(official, computed, min(5, n)),
        "top10_overlap": top_overlap(official, computed, min(10, n)),
        "top20_overlap": top_overlap(official, computed, min(20, n)),
        "top20pct_k": top20pct_k,
        "top20pct_overlap": top_overlap(official, computed, top20pct_k),
        "top20pct_ratio": top_overlap(official, computed, top20pct_k) / top20pct_k,
    }


def build_summary(files: Iterable[Path], official_col: str) -> pd.DataFrame:
    rows: list[dict] = []

    for path in files:
        year = extract_year(path)
        df = pd.read_csv(path)

        if official_col not in df.columns:
            raise ValueError(f"Hiányzik a(z) {official_col} oszlop ebből: {path}")

        computed_cols = rank_columns(df, official_col)
        if not computed_cols:
            raise ValueError(f"Nem találtam számított rank_* oszlopot ebben: {path}")

        for rank_col in computed_cols:
            rows.append(compare_one(df, year, rank_col, official_col))

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["year", "weight"], kind="stable").reset_index(drop=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create rank_comparison_all_years.csv from yearly clean ranking CSV files."
    )
    parser.add_argument("files", nargs="+", type=Path, help="Yearly clean CSV files, e.g. 2019_clean.csv")
    parser.add_argument("-o", "--output", type=Path, default=Path("rank_comparison_all_years.csv"))
    parser.add_argument("--official-col", default="rank_official")
    args = parser.parse_args()

    summary = build_summary(args.files, args.official_col)
    summary.to_csv(args.output, index=False, float_format="%.12g")
    print(f"Kész: {args.output} ({len(summary)} sor)")


if __name__ == "__main__":
    main()
