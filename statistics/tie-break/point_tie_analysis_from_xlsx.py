#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tie-break point-tie analysis from Chess Results final ranking XLSX files.

The script is designed for files like:
    2008_final.xlsx

Expected Chess Results structure:
    - A header row containing: Rk., Team, Team, Games, TB1, ...
    - TB1 is treated as the main point score.
    - The second Team column is treated as the team code.

Recommended location:
    statistics/tiebreak/point_tie_analysis_from_xlsx.py

Example run from project root:
    python statistics/tiebreak/point_tie_analysis_from_xlsx.py --input-dir chess/final_rankings

Outputs:
    statistics/tiebreak/results/point_tie_summary.csv
    statistics/tiebreak/results/point_ties_table.tex
    statistics/tiebreak/results/largest_tie_groups_table.tex
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Optional

import pandas as pd


def extract_year(path: Path) -> int:
    match = re.search(r"(20\d{2})", path.name)
    if not match:
        raise ValueError(f"Could not extract year from file name: {path}")
    return int(match.group(1))


def find_header_row(raw: pd.DataFrame) -> int:
    """
    Finds the Chess Results header row containing 'Rk.' and 'TB1'.
    """
    for idx, row in raw.iterrows():
        values = [str(x).strip() for x in row.tolist() if pd.notna(x)]
        if "Rk." in values and "TB1" in values:
            return idx

    raise ValueError("Could not find header row containing 'Rk.' and 'TB1'.")


def find_column_indices(header_values: list[str]) -> dict:
    clean = [str(x).strip() if pd.notna(x) else "" for x in header_values]

    def first_index(name: str) -> int:
        if name not in clean:
            raise ValueError(f"Missing required column: {name}")
        return clean.index(name)

    rank_col = first_index("Rk.")
    games_col = first_index("Games")
    points_col = first_index("TB1")

    team_cols = [i for i, value in enumerate(clean) if value == "Team"]

    if len(team_cols) == 0:
        raise ValueError("Missing required column: Team")

    if len(team_cols) >= 2:
        team_code_candidates = [i for i in team_cols if i < games_col]
        team_code_col = team_code_candidates[-1]
        previous_team_cols = [i for i in team_cols if i < team_code_col]
        team_name_col = previous_team_cols[-1] if previous_team_cols else team_code_col
    else:
        # Egyes Chess Results exportokban csak egy Team oszlop van.
        # Ilyenkor ugyanazt használjuk névnek és azonosítónak is.
        team_name_col = team_cols[0]
        team_code_col = team_cols[0]

    return {
        "rank": rank_col,
        "team_name": team_name_col,
        "team_code": team_code_col,
        "games": games_col,
        "points": points_col,
    }

def read_final_ranking_xlsx(path: Path) -> pd.DataFrame:
    """
    Extracts official final ranking data from a Chess Results XLSX file.
    """
    raw = pd.read_excel(path, header=None, engine="openpyxl")

    header_idx = find_header_row(raw)
    header_values = raw.iloc[header_idx].tolist()
    cols = find_column_indices(header_values)

    data = raw.iloc[header_idx + 1:].copy()

    out = pd.DataFrame({
        "official_rank": data.iloc[:, cols["rank"]],
        "team_name": data.iloc[:, cols["team_name"]],
        "team_code": data.iloc[:, cols["team_code"]],
        "games": data.iloc[:, cols["games"]],
        "points": data.iloc[:, cols["points"]],
    })

    out["official_rank"] = pd.to_numeric(out["official_rank"], errors="coerce")
    out["games"] = pd.to_numeric(out["games"], errors="coerce")
    out["points"] = pd.to_numeric(out["points"], errors="coerce")

    out = out.dropna(subset=["official_rank", "team_code", "points"])

    out["official_rank"] = out["official_rank"].astype(int)
    out["team_name"] = out["team_name"].astype(str).str.strip()
    out["team_code"] = out["team_code"].astype(str).str.strip()

    # Drop possible non-ranking trailing rows.
    out = out[out["official_rank"] > 0].copy()

    return out


def analyse_year(df_year: pd.DataFrame, year: int) -> dict:
    total_teams = len(df_year)

    point_counts = df_year["points"].value_counts().sort_index(ascending=False)
    tied_groups = point_counts[point_counts > 1]

    tied_team_count = int(tied_groups.sum()) if not tied_groups.empty else 0
    tie_ratio = tied_team_count / total_teams if total_teams else 0.0
    largest_tie_group = int(tied_groups.max()) if not tied_groups.empty else 1
    number_of_tie_groups = int(len(tied_groups))

    top_ties = tied_groups.sort_values(ascending=False).head(5)

    row = {
        "year": year,
        "total_teams": total_teams,
        "tied_team_count": tied_team_count,
        "tie_ratio": round(tie_ratio, 3),
        "largest_tie_group": largest_tie_group,
        "number_of_tie_groups": number_of_tie_groups,
    }

    for idx, value in enumerate(top_ties.tolist(), start=1):
        row[f"top_tie_{idx}"] = int(value)

    return row


def generate_point_ties_latex(df: pd.DataFrame) -> str:
    lines = []
    lines.append(r"\begin{table}[h!]")
    lines.append(r"\centering")
    lines.append(r"\caption{Pontazonosságok a vizsgált sakkolimpiákon}")
    lines.append(r"\label{tab:point_ties}")
    lines.append(r"\begin{tabular}{lcccc}")
    lines.append(r"\hline")
    lines.append(r"Év & Csapatok száma & Pontazonos csapatok & Arány & Legnagyobb csoport \\")
    lines.append(r"\hline")

    for _, row in df.iterrows():
        lines.append(
            f"{int(row['year'])} & "
            f"{int(row['total_teams'])} & "
            f"{int(row['tied_team_count'])} & "
            f"{row['tie_ratio']:.3f} & "
            f"{int(row['largest_tie_group'])} \\\\"
        )

    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")
    return "\n".join(lines)


def generate_largest_groups_latex(df: pd.DataFrame) -> str:
    lines = []
    lines.append(r"\begin{table}[h!]")
    lines.append(r"\centering")
    lines.append(r"\caption{A legnagyobb pontazonos csoportok mérete évenként}")
    lines.append(r"\label{tab:largest_tie_groups}")
    lines.append(r"\begin{tabular}{lccccc}")
    lines.append(r"\hline")
    lines.append(r"Év & 1. & 2. & 3. & 4. & 5. \\")
    lines.append(r"\hline")

    for _, row in df.iterrows():
        values = []
        for i in range(1, 6):
            col = f"top_tie_{i}"
            if col in df.columns and pd.notna(row.get(col)):
                values.append(str(int(row[col])))
            else:
                values.append("-")

        lines.append(f"{int(row['year'])} & " + " & ".join(values) + r" \\")

    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    lines.append(r"\end{table}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("chess/final_rankings"),
        help="Directory containing *_final.xlsx files.",
    )
    parser.add_argument(
        "--pattern",
        type=str,
        default="*_final.xlsx",
        help="Glob pattern for final ranking XLSX files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("statistics/tiebreak/results"),
        help="Output directory.",
    )
    args = parser.parse_args()

    files = sorted(args.input_dir.glob(args.pattern))

    if not files:
        raise FileNotFoundError(f"No files found: {args.input_dir / args.pattern}")

    summary_rows = []
    extracted_all = []

    for path in files:
        year = extract_year(path)
        print(f"Reading {year}: {path}")

        ranking = read_final_ranking_xlsx(path)
        ranking.insert(0, "year", year)

        extracted_all.append(ranking)
        summary_rows.append(analyse_year(ranking, year))

    args.output_dir.mkdir(parents=True, exist_ok=True)

    summary = pd.DataFrame(summary_rows).sort_values("year")
    all_rankings = pd.concat(extracted_all, ignore_index=True)

    summary_path = args.output_dir / "point_tie_summary.csv"
    extracted_path = args.output_dir / "official_rankings_extracted.csv"
    table1_path = args.output_dir / "point_ties_table.tex"
    table2_path = args.output_dir / "largest_tie_groups_table.tex"

    summary.to_csv(summary_path, index=False)
    all_rankings.to_csv(extracted_path, index=False)

    table1_path.write_text(generate_point_ties_latex(summary), encoding="utf-8")
    table2_path.write_text(generate_largest_groups_latex(summary), encoding="utf-8")

    print("\n=== SUMMARY ===")
    print(summary.to_string(index=False))

    print("\nSaved:")
    print(summary_path)
    print(extracted_path)
    print(table1_path)
    print(table2_path)


if __name__ == "__main__":
    main()
