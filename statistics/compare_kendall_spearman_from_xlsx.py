#!/usr/bin/env python3
"""
XLSX final rankingekből Kendall/Spearman összehasonlítás évenként.

Bemenet: chess/final_rankings/*_final.xlsx
Kimenet: rank_comparison_all_years_simple.csv

Csak ezt számolja:
- year
- weight: A/B/C/D
- n: összehasonlított csapatok száma
- kendall_tau
- spearman_rho

Szűrés: csak azok a csapatok kerülnek be, ahol Games >= 8 az official ranking táblában.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

try:
    from scipy.stats import kendalltau, spearmanr
except ImportError as exc:
    raise SystemExit(
        "Hiányzik a scipy. Telepítés: pip install scipy pandas openpyxl"
    ) from exc


WEIGHT_BLOCKS = {
    "A": {"rank_col": 14, "code_col": 15},
    "B": {"rank_col": 18, "code_col": 19},
    "C": {"rank_col": 22, "code_col": 23},
    "D": {"rank_col": 26, "code_col": 27},
}


def extract_year(path: Path) -> int:
    """Év kinyerése a fájlnévből, pl. 2018_final.xlsx -> 2018."""
    match = re.search(r"(20\d{2})", path.name)
    if not match:
        raise ValueError(f"Nem találok évet a fájlnévben: {path}")
    return int(match.group(1))


def read_official_ranking(raw: pd.DataFrame, min_games: int) -> pd.DataFrame:
    """
    Official ranking rész olvasása.

    A megfigyelt XLSX layout alapján:
    - adat kezdete: 5. sor, azaz index 5
    - official rank: col 0
    - team code: col 4
    - games: col 5
    """
    official = raw.iloc[5:, [0, 4, 5]].copy()
    official.columns = ["rank_official", "team_code", "games"]

    official["rank_official"] = pd.to_numeric(official["rank_official"], errors="coerce")
    official["games"] = pd.to_numeric(official["games"], errors="coerce")
    official["team_code"] = official["team_code"].astype(str).str.strip()

    official = official.dropna(subset=["rank_official", "games"])
    official = official[official["team_code"].ne("")]
    official = official[official["games"] >= min_games]

    return official[["team_code", "games", "rank_official"]]


def read_llsm_block(raw: pd.DataFrame, weight: str) -> pd.DataFrame:
    """
    Egy A/B/C/D LLSM blokk olvasása.

    A megfigyelt XLSX layout alapján minden blokkban:
    - helyezes = rank_col
    - csapatkod = code_col
    """
    cols = WEIGHT_BLOCKS[weight]
    rank_col = cols["rank_col"]
    code_col = cols["code_col"]

    llsm = raw.iloc[5:, [rank_col, code_col]].copy()
    llsm.columns = [f"rank_{weight}", "team_code"]

    llsm[f"rank_{weight}"] = pd.to_numeric(llsm[f"rank_{weight}"], errors="coerce")
    llsm["team_code"] = llsm["team_code"].astype(str).str.strip()

    llsm = llsm.dropna(subset=[f"rank_{weight}"])
    llsm = llsm[llsm["team_code"].ne("")]

    return llsm[["team_code", f"rank_{weight}"]]


def compare_one_file(path: Path, min_games: int) -> list[dict]:
    year = extract_year(path)
    raw = pd.read_excel(path, header=None)

    official = read_official_ranking(raw, min_games=min_games)
    rows = []

    for weight in ["A", "B", "C", "D"]:
        llsm = read_llsm_block(raw, weight)
        merged = official.merge(llsm, on="team_code", how="inner")

        official_rank = merged["rank_official"]
        llsm_rank = merged[f"rank_{weight}"]

        kendall_tau = kendalltau(official_rank, llsm_rank).statistic
        spearman_rho = spearmanr(official_rank, llsm_rank).statistic

        rows.append(
            {
                "year": year,
                "weight": weight,
                "n": len(merged),
                "kendall_tau": kendall_tau,
                "spearman_rho": spearman_rho,
            }
        )

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Kendall/Spearman összehasonlítás final ranking XLSX-ekből."
    )
    parser.add_argument(
        "input_dir",
        nargs="?",
        default="chess/final_rankings",
        help="Mappa, ahol a *_final.xlsx fájlok vannak. Default: chess/final_rankings",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="rank_comparison_all_years_simple.csv",
        help="Kimeneti CSV neve.",
    )
    parser.add_argument(
        "--min-games",
        type=int,
        default=1,
        help="Minimum lejátszott mérkőzések száma. 11",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    files = sorted(input_dir.glob("*_final.xlsx"))

    if not files:
        raise SystemExit(f"Nincs *_final.xlsx fájl itt: {input_dir}")

    all_rows = []
    for path in files:
        all_rows.extend(compare_one_file(path, min_games=args.min_games))

    out = pd.DataFrame(all_rows).sort_values(["year", "weight"])
    out.to_csv(args.output, index=False)

    print(f"Kész: {args.output}")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
