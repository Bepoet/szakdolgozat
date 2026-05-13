#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLSM tie-break elemzés sakkolimpiák végső rangsoraira.

A script célja:
  1. azonos pontszámú csapatcsoportok (tie-break csoportok) képzése;
  2. a hivatalos tie-break sorrend és az LLSM sorrend lokális összehasonlítása;
  3. a pontazonos csapatpárok globális, összesített vizsgálata;
  4. opcionálisan hibrid rangsor készítése: pontszám szerinti elsődleges rendezés,
     LLSM szerinti másodlagos rendezés.

Bemenet:
  - Chess-Results alapú, kiegészített *_final.xlsx fájlok, amelyekben a hivatalos
    végeredmény mellett szerepelnek az A/B/C/D LLSM blokkok is.

Alapértelmezett használat a projekt gyökeréből:
  python tiebreak_analysis_full.py

Tipikus projektstruktúra:
  chess/final_rankings/2008_final.xlsx
  chess/final_rankings/2010_final.xlsx
  ...

Explicit használat:
  python tiebreak_analysis_full.py --input-dir chess/final_rankings --outdir statistics/tiebreak

Vagy konkrét fájlokra:
  python tiebreak_analysis_full.py --input 2008_final.xlsx 2010_final.xlsx --outdir statistics/tiebreak

Kimenetek:
  statistics/tiebreak/tiebreak_group_summary.csv
  statistics/tiebreak/tiebreak_pair_differences.csv
  statistics/tiebreak/tiebreak_group_orders.csv
  statistics/tiebreak/tiebreak_local_rank_shifts.csv
  statistics/tiebreak/tiebreak_hybrid_rankings.csv
  statistics/tiebreak/tiebreak_global_summary.csv
  statistics/tiebreak/tiebreak_year_summary.csv

Megjegyzés:
  A lokális elemzés csak azonos pontszámú csoportokon belül hasonlítja össze
  a hivatalos tie-break sorrendet és az LLSM sorrendet. Ezért a kapott mutatók
  közvetlenül a tie-break viselkedést mérik, nem a teljes rangsor reprodukcióját.
"""

from __future__ import annotations

import argparse
import math
import re
from itertools import combinations
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

WEIGHTS: Tuple[str, ...] = ("A", "B", "C", "D")


# -----------------------------------------------------------------------------
# Általános segédfüggvények
# -----------------------------------------------------------------------------


def find_year(path: Path, fallback: Optional[int] = None) -> int:
    m = re.search(r"(20\d{2})", path.name)
    if m:
        return int(m.group(1))
    if fallback is not None:
        return int(fallback)
    raise ValueError(f"Nem található év a fájlnévben: {path.name}")


def clean_str(x: object) -> str:
    if pd.isna(x):
        return ""
    return str(x).strip()


def to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def safe_div(num: float, den: float) -> float:
    return float(num) / float(den) if den else float("nan")


def first_nonempty(values: Iterable[object]) -> Optional[str]:
    for v in values:
        s = clean_str(v)
        if s:
            return s
    return None


def locate_header_row(raw: pd.DataFrame) -> int:
    """Megkeresi a Chess-Results fejlécsort."""
    for idx, row in raw.iterrows():
        vals = [clean_str(x) for x in row.tolist() if clean_str(x)]
        if "Rk." in vals and "Games" in vals and any(v.startswith("TB") for v in vals):
            return int(idx)
    raise ValueError("Nem található a hivatalos táblázat fejléce. Várt mezők: Rk., Games, TB1.")


def header_indices(header: Sequence[str], name: str) -> List[int]:
    return [i for i, h in enumerate(header) if h == name]


# -----------------------------------------------------------------------------
# Bemenet beolvasása
# -----------------------------------------------------------------------------


def parse_final_xlsx(path: Path, year: Optional[int] = None, score_col: str = "TB1") -> pd.DataFrame:
    """
    Beolvassa a *_final.xlsx fájlt.

    A Chess-Results exportok nem teljesen egységesek:
      - régebbi években gyakran két 'Team' oszlop van: név és csapatkód;
      - újabb években van 'FED' oszlop, amely a csapatkódot tartalmazza;
      - a 2024-es fájlban például a csapatkód a FED oszlopban szerepel.

    Ezért a hivatalos rész oszlopait a fejléc alapján, nem fix indexekkel keressük.
    """
    raw = pd.read_excel(path, header=None, engine="openpyxl")
    header_row = locate_header_row(raw)
    title_row = header_row - 1

    header = [clean_str(x) for x in raw.iloc[header_row].tolist()]
    titles = [clean_str(x) for x in raw.iloc[title_row].tolist()] if title_row >= 0 else ["" for _ in header]
    data = raw.iloc[header_row + 1 :].copy().reset_index(drop=True)

    def idx_required(name: str) -> int:
        inds = header_indices(header, name)
        if not inds:
            raise ValueError(f"Hiányzó hivatalos oszlop: {name} ({path})")
        return inds[0]

    rank_idx = idx_required("Rk.")
    games_idx = idx_required("Games")

    # Pontszám és segédpontok.
    tb_indices = {h: i for i, h in enumerate(header) if re.fullmatch(r"TB\d+", h)}
    if score_col not in tb_indices:
        raise ValueError(f"A pontszám oszlop nem található: {score_col}. Elérhető TB oszlopok: {sorted(tb_indices)}")

    # Csapatnév és csapatkód felismerése.
    team_inds = header_indices(header, "Team")
    fed_inds = header_indices(header, "FED")

    if not team_inds:
        raise ValueError(f"Nem található Team oszlop: {path}")

    team_name_candidates = [i for i in team_inds if i < games_idx]

    if fed_inds:
        # Újabb Chess-Results exportoknál a FED tartalmazza a csapatkódot: UZB, IND2, HUN1 stb.
        # A név ilyenkor a Games előtti Team oszlop.
        team_code_idx = fed_inds[0]
        team_name_idx = team_name_candidates[-1] if team_name_candidates else team_inds[0]
    else:
        # Régebbi exportoknál két Team oszlop van: előbb a név, utána a csapatkód.
        # Példa: col3 = Armenia, col4 = ARM.
        team_name_idx = team_name_candidates[0] if team_name_candidates else team_inds[0]
        code_candidates = [i for i in team_name_candidates if i != team_name_idx]
        team_code_idx = code_candidates[-1] if code_candidates else team_name_idx

    base = pd.DataFrame()
    base["year"] = find_year(path, year)
    base["rank_official"] = to_numeric(data.iloc[:, rank_idx])
    base["team_code"] = data.iloc[:, team_code_idx].map(clean_str)
    base["team_name"] = data.iloc[:, team_name_idx].map(clean_str)
    base["games"] = to_numeric(data.iloc[:, games_idx])

    # W-D-L oszlopok, ha vannak.
    for label, out_name in [("+", "wins"), ("=", "draws"), ("-", "losses")]:
        inds = header_indices(header, label)
        if inds:
            base[out_name] = to_numeric(data.iloc[:, inds[0]])

    for tb_name, idx in sorted(tb_indices.items(), key=lambda x: int(x[0][2:])):
        base[tb_name] = to_numeric(data.iloc[:, idx])

    base = base.dropna(subset=["rank_official", "team_code"]).copy()
    base = base[base["team_code"].astype(str).str.len() > 0].copy()
    base["rank_official"] = base["rank_official"].astype(int)
    base["score"] = to_numeric(base[score_col])

    # LLSM blokkok: a cím sorában 'A llsm', 'B llsm', ...;
    # a fejléc sorában: helyezes, csapatkod, llsm_suly.
    for w in WEIGHTS:
        starts = [i for i, value in enumerate(titles) if value.lower() == f"{w} llsm".lower()]
        if not starts:
            continue
        start = starts[0]
        if start + 2 >= data.shape[1]:
            continue
        block = data.iloc[:, [start, start + 1, start + 2]].copy()
        block.columns = [f"rank_{w}", "team_code", f"llsm_weight_{w}"]
        block["team_code"] = block["team_code"].map(clean_str)
        block[f"rank_{w}"] = to_numeric(block[f"rank_{w}"])
        block[f"llsm_weight_{w}"] = to_numeric(block[f"llsm_weight_{w}"])
        block = block.dropna(subset=[f"rank_{w}", "team_code"]).copy()
        block = block[block["team_code"].astype(str).str.len() > 0].copy()
        block[f"rank_{w}"] = block[f"rank_{w}"].astype(int)
        # Ha valamiért duplikált kód lenne, a legjobb LLSM helyezést tartjuk meg.
        block = block.sort_values(f"rank_{w}").drop_duplicates("team_code", keep="first")
        base = base.merge(block, on="team_code", how="left")

    cols = [
        "year", "team_code", "team_name", "rank_official", "score", "games",
        *[c for c in ["wins", "draws", "losses"] if c in base.columns],
        *[c for c in sorted([c for c in base.columns if re.fullmatch(r"TB\d+", c)], key=lambda x: int(x[2:]))],
        *[f"rank_{w}" for w in WEIGHTS if f"rank_{w}" in base.columns],
        *[f"llsm_weight_{w}" for w in WEIGHTS if f"llsm_weight_{w}" in base.columns],
    ]
    return base[cols].sort_values("rank_official").reset_index(drop=True)


# -----------------------------------------------------------------------------
# Rangkorreláció és tie-break mutatók
# -----------------------------------------------------------------------------


def spearman_from_positions(x: Sequence[int], y: Sequence[int]) -> float:
    n = len(x)
    if n < 2:
        return float("nan")
    d2 = sum((int(a) - int(b)) ** 2 for a, b in zip(x, y))
    return 1.0 - (6.0 * d2) / (n * (n * n - 1))


def kendall_from_discordance(discordant: int, total_pairs: int) -> float:
    if total_pairs == 0:
        return float("nan")
    concordant = total_pairs - discordant
    return (concordant - discordant) / total_pairs


def local_positions(group: pd.DataFrame, rank_col: str) -> pd.Series:
    ordered = group.sort_values([rank_col, "rank_official"], ascending=[True, True])
    return pd.Series(range(1, len(ordered) + 1), index=ordered.index)


def discordant_pairs_for_group(group: pd.DataFrame, rank_col: str) -> Tuple[int, int, List[dict]]:
    """Eltérő párok listája egy azonos pontszámú csoporton belül."""
    total = 0
    disc = 0
    rows: List[dict] = []
    records = group.to_dict("records")

    for a, b in combinations(records, 2):
        off_cmp = int(np.sign(a["rank_official"] - b["rank_official"]))
        llsm_cmp = int(np.sign(a[rank_col] - b[rank_col]))
        if off_cmp == 0 or llsm_cmp == 0:
            continue
        total += 1
        if off_cmp != llsm_cmp:
            disc += 1
            rows.append({
                "team_a_code": a["team_code"],
                "team_a_name": a["team_name"],
                "team_b_code": b["team_code"],
                "team_b_name": b["team_name"],
                "official_rank_a": int(a["rank_official"]),
                "official_rank_b": int(b["rank_official"]),
                "llsm_rank_a": int(a[rank_col]),
                "llsm_rank_b": int(b[rank_col]),
                "official_order": f"{a['team_code']} > {b['team_code']}" if off_cmp < 0 else f"{b['team_code']} > {a['team_code']}",
                "llsm_order": f"{a['team_code']} > {b['team_code']}" if llsm_cmp < 0 else f"{b['team_code']} > {a['team_code']}",
            })
    return disc, total, rows


# -----------------------------------------------------------------------------
# Elemzés
# -----------------------------------------------------------------------------


def analyze_one(df: pd.DataFrame, year: int, min_group_size: int = 2) -> Dict[str, pd.DataFrame]:
    group_rows: List[dict] = []
    pair_rows: List[dict] = []
    order_rows: List[dict] = []
    local_shift_rows: List[dict] = []
    hybrid_frames: List[pd.DataFrame] = []
    global_rows: List[dict] = []

    available_weights = [w for w in WEIGHTS if f"rank_{w}" in df.columns and df[f"rank_{w}"].notna().any()]
    if not available_weights:
        raise ValueError(f"{year}: nem található LLSM rangoszlop: rank_A, rank_B, rank_C vagy rank_D.")

    for w in available_weights:
        rank_col = f"rank_{w}"
        work = df.dropna(subset=["score", "rank_official", rank_col]).copy()
        work["rank_official"] = work["rank_official"].astype(int)
        work[rank_col] = work[rank_col].astype(int)

        # Hibrid rangsor: pontszám csökkenően, azon belül LLSM rang növekvően.
        hybrid = work.sort_values(["score", rank_col, "rank_official"], ascending=[False, True, True]).copy()
        hybrid["hybrid_rank"] = range(1, len(hybrid) + 1)
        hybrid["weight"] = w
        hybrid["hybrid_rank_shift"] = hybrid["hybrid_rank"] - hybrid["rank_official"]
        hybrid_frames.append(
            hybrid[["year", "weight", "team_code", "team_name", "score", "rank_official", rank_col, "hybrid_rank", "hybrid_rank_shift"]]
            .rename(columns={rank_col: "llsm_rank"})
        )

        tied_total = 0
        tied_disc = 0
        tied_groups = 0
        changed_teams = set()
        largest_group = 0

        for score, group in work.groupby("score", dropna=True):
            if len(group) < min_group_size:
                continue
            tied_groups += 1
            largest_group = max(largest_group, len(group))
            group = group.sort_values("rank_official").copy()

            group["official_local_rank"] = local_positions(group, "rank_official").astype(int)
            group["llsm_local_rank"] = local_positions(group, rank_col).astype(int)
            group["local_rank_shift"] = group["llsm_local_rank"] - group["official_local_rank"]
            group["weight"] = w

            disc, total, pair_details = discordant_pairs_for_group(group, rank_col)
            tied_total += total
            tied_disc += disc

            for pr in pair_details:
                pr.update({"year": year, "weight": w, "score": score})
                pair_rows.append(pr)
                changed_teams.add(pr["team_a_code"])
                changed_teams.add(pr["team_b_code"])

            tau = kendall_from_discordance(disc, total)
            rho = spearman_from_positions(
                group.sort_values("rank_official")["official_local_rank"].astype(int).tolist(),
                group.sort_values("rank_official")["llsm_local_rank"].astype(int).tolist(),
            )

            group_rows.append({
                "year": year,
                "weight": w,
                "score": score,
                "group_size": int(len(group)),
                "kendall_tau_local": tau,
                "spearman_rho_local": rho,
                "discordant_pairs": int(disc),
                "total_pairs": int(total),
                "discordant_ratio": safe_div(disc, total),
                "mean_abs_local_shift": float(group["local_rank_shift"].abs().mean()),
                "max_abs_local_shift": int(group["local_rank_shift"].abs().max()),
                "official_first": first_nonempty(group.sort_values("rank_official")["team_code"]),
                "llsm_first": first_nonempty(group.sort_values(rank_col)["team_code"]),
            })

            order_rows.append({
                "year": year,
                "weight": w,
                "score": score,
                "group_size": int(len(group)),
                "official_order": " > ".join(group.sort_values("rank_official")["team_code"].astype(str).tolist()),
                "llsm_order": " > ".join(group.sort_values(rank_col)["team_code"].astype(str).tolist()),
            })

            keep_cols = ["year", "weight", "score", "team_code", "team_name", "rank_official", rank_col,
                         "official_local_rank", "llsm_local_rank", "local_rank_shift"]
            local_shift_rows.extend(
                group[keep_cols].rename(columns={rank_col: "llsm_rank"}).to_dict("records")
            )

        # Globális tie-break metrika: az összes pontazonos pár között mennyi a sorrendcsere.
        tied_tau = kendall_from_discordance(tied_disc, tied_total)

        # Globális hibrid rangkorreláció: teljes rangsor, de csak a tie-break módosul.
        n = len(hybrid)
        official_order = hybrid.sort_values("rank_official")["team_code"].tolist()
        hybrid_pos = hybrid.set_index("team_code")["hybrid_rank"].to_dict()
        spearman_hybrid = spearman_from_positions(list(range(1, n + 1)), [int(hybrid_pos[c]) for c in official_order])

        # Kendall a hivatalos és hibrid rangsor között.
        ranks = hybrid.set_index("team_code")[["rank_official", "hybrid_rank"]].to_dict("index")
        disc_hybrid = 0
        total_hybrid = 0
        for c1, c2 in combinations(ranks.keys(), 2):
            off_cmp = int(np.sign(ranks[c1]["rank_official"] - ranks[c2]["rank_official"]))
            hyb_cmp = int(np.sign(ranks[c1]["hybrid_rank"] - ranks[c2]["hybrid_rank"]))
            if off_cmp == 0 or hyb_cmp == 0:
                continue
            total_hybrid += 1
            if off_cmp != hyb_cmp:
                disc_hybrid += 1
        kendall_hybrid = kendall_from_discordance(disc_hybrid, total_hybrid)

        global_rows.append({
            "year": year,
            "weight": w,
            "n_teams": int(len(work)),
            "n_tied_groups": int(tied_groups),
            "largest_tied_group": int(largest_group),
            "tied_pairs_total": int(tied_total),
            "tied_pairs_discordant": int(tied_disc),
            "tied_pairs_discordant_ratio": safe_div(tied_disc, tied_total),
            "tied_pairs_kendall_tau": tied_tau,
            "teams_in_discordant_tied_pairs": int(len(changed_teams)),
            "hybrid_kendall_tau_global": kendall_hybrid,
            "hybrid_spearman_rho_global": spearman_hybrid,
            "hybrid_mean_abs_shift": float(hybrid["hybrid_rank_shift"].abs().mean()),
            "hybrid_max_abs_shift": int(hybrid["hybrid_rank_shift"].abs().max()),
        })

    return {
        "group_summary": pd.DataFrame(group_rows),
        "pair_differences": pd.DataFrame(pair_rows),
        "group_orders": pd.DataFrame(order_rows),
        "local_rank_shifts": pd.DataFrame(local_shift_rows),
        "hybrid_rankings": pd.concat(hybrid_frames, ignore_index=True) if hybrid_frames else pd.DataFrame(),
        "global_summary": pd.DataFrame(global_rows),
    }


# -----------------------------------------------------------------------------
# Összesítés és fájlkezelés
# -----------------------------------------------------------------------------


def default_input_files() -> List[Path]:
    candidates: List[Path] = []
    for folder in [Path("chess/final_rankings"), Path("final_rankings"), Path(".")]:
        if folder.exists():
            candidates.extend(sorted(folder.glob("*_final.xlsx")))
    # Duplikátumok eltávolítása, sorrend megtartása.
    seen = set()
    unique = []
    for p in candidates:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            unique.append(p)
    return unique


def read_inputs(args: argparse.Namespace) -> List[Tuple[int, pd.DataFrame, Path]]:
    files: List[Path] = []
    if args.input:
        files.extend(Path(p) for p in args.input)
    if args.input_dir:
        files.extend(sorted(Path(args.input_dir).glob(args.xlsx_glob)))
    if not files:
        files = default_input_files()
    if not files:
        raise ValueError(
            "Nem található bemeneti fájl. Add meg: --input-dir chess/final_rankings "
            "vagy --input 2008_final.xlsx ..."
        )

    out: List[Tuple[int, pd.DataFrame, Path]] = []
    for path in files:
        if not path.exists():
            raise FileNotFoundError(path)
        year = find_year(path, args.year)
        df = parse_final_xlsx(path, year=year, score_col=args.score_col)
        out.append((year, df, path))
    return out


def build_year_summary(global_summary: pd.DataFrame) -> pd.DataFrame:
    if global_summary.empty:
        return pd.DataFrame()
    agg = global_summary.groupby("year", as_index=False).agg(
        weights=("weight", lambda x: ",".join(sorted(map(str, x)))),
        n_teams=("n_teams", "max"),
        n_tied_groups_mean=("n_tied_groups", "mean"),
        tied_pairs_total_mean=("tied_pairs_total", "mean"),
        tied_pairs_discordant_mean=("tied_pairs_discordant", "mean"),
        tied_pairs_discordant_ratio_mean=("tied_pairs_discordant_ratio", "mean"),
        tied_pairs_discordant_ratio_min=("tied_pairs_discordant_ratio", "min"),
        tied_pairs_discordant_ratio_max=("tied_pairs_discordant_ratio", "max"),
        tied_pairs_kendall_tau_mean=("tied_pairs_kendall_tau", "mean"),
        hybrid_spearman_rho_global_mean=("hybrid_spearman_rho_global", "mean"),
        hybrid_kendall_tau_global_mean=("hybrid_kendall_tau_global", "mean"),
    )
    return agg


def write_outputs(results: List[Dict[str, pd.DataFrame]], outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    mapping = {
        "group_summary": "tiebreak_group_summary.csv",
        "pair_differences": "tiebreak_pair_differences.csv",
        "group_orders": "tiebreak_group_orders.csv",
        "local_rank_shifts": "tiebreak_local_rank_shifts.csv",
        "hybrid_rankings": "tiebreak_hybrid_rankings.csv",
        "global_summary": "tiebreak_global_summary.csv",
    }

    combined: Dict[str, pd.DataFrame] = {}
    for key, filename in mapping.items():
        frames = [r[key] for r in results if key in r and not r[key].empty]
        df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        combined[key] = df
        df.to_csv(outdir / filename, index=False, encoding="utf-8")

    year_summary = build_year_summary(combined["global_summary"])
    year_summary.to_csv(outdir / "tiebreak_year_summary.csv", index=False, encoding="utf-8")


def print_short_summary(outdir: Path) -> None:
    summary_path = outdir / "tiebreak_global_summary.csv"
    if not summary_path.exists():
        print("Nem készült globális összegzés.")
        return
    df = pd.read_csv(summary_path)
    if df.empty:
        print("Üres globális összegzés.")
        return
    cols = [
        "year", "weight", "n_tied_groups", "tied_pairs_total",
        "tied_pairs_discordant", "tied_pairs_discordant_ratio",
        "tied_pairs_kendall_tau", "hybrid_spearman_rho_global",
    ]
    cols = [c for c in cols if c in df.columns]
    print("\nTie-break globális összegzés:")
    print(df[cols].to_string(index=False))
    print(f"\nKimeneti mappa: {outdir}")


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------


def build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="LLSM tie-break elemzés azonos pontszámú csoportokra.")
    p.add_argument("--input", nargs="*", help="Egy vagy több *_final.xlsx fájl.")
    p.add_argument("--input-dir", help="Mappa, amelyben a bemeneti *_final.xlsx fájlok vannak.")
    p.add_argument("--xlsx-glob", default="*_final.xlsx", help="Glob minta --input-dir esetén. Alap: *_final.xlsx")
    p.add_argument("--outdir", default="statistics/tiebreak", help="Kimeneti mappa. Alap: statistics/tiebreak")
    p.add_argument("--year", type=int, default=None, help="Év, ha a fájlnévből nem olvasható ki.")
    p.add_argument("--score-col", default="TB1", help="A pontszámot tartalmazó oszlop neve. Alap: TB1")
    p.add_argument("--min-group-size", type=int, default=2, help="Minimális pontcsoportméret. Alap: 2")
    return p


def main() -> None:
    args = build_argparser().parse_args()
    inputs = read_inputs(args)
    all_results: List[Dict[str, pd.DataFrame]] = []
    for year, df, path in inputs:
        print(f"Elemzés: {path} ({year}), csapatok: {len(df)}")
        all_results.append(analyze_one(df, year=year, min_group_size=args.min_group_size))
    outdir = Path(args.outdir)
    write_outputs(all_results, outdir)
    print_short_summary(outdir)


if __name__ == "__main__":
    main()