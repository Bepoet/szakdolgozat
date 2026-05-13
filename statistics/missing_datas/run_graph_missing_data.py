#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Graph-based missing-data analysis for chess tournament comparison graphs.

Recommended location in project:
    statistics/graph/run_graph_missing_data.py

Run examples from project root:
    python statistics/graph/run_graph_missing_data.py --input chess/chess_olympiad_2024/merged.txt --year 2024
    python statistics/graph/run_graph_missing_data.py --all-olympiads

Output:
    statistics/graph/results/graph_missing_results.csv
"""

from __future__ import annotations

import argparse
import random
import re
from pathlib import Path
from typing import Iterable, List, Tuple, Optional

import pandas as pd
import networkx as nx


Match = Tuple[str, str, float, float]


def read_merged_txt(path: Path) -> Tuple[List[str], List[Match]]:
    with path.open("r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines()]

    if len(lines) < 2:
        raise ValueError(f"File is too short: {path}")

    n = int(lines[0])
    teams = [x.strip() for x in lines[1].split(",") if x.strip()]

    if len(teams) != n:
        raise ValueError(
            f"Team count mismatch in {path}: first line says {n}, "
            f"but team list contains {len(teams)} teams."
        )

    matches: List[Match] = []

    for line_no, line in enumerate(lines[2:], start=3):
        if not line:
            continue

        parts = [x.strip() for x in line.split(",")]
        if len(parts) != 4:
            raise ValueError(f"Invalid match line in {path}, line {line_no}: {line!r}")

        t1, t2, s1, s2 = parts
        matches.append((t1, t2, float(s1), float(s2)))

    return teams, matches


def build_graph(teams: Iterable[str], matches: Iterable[Match]) -> nx.Graph:
    G = nx.Graph()
    G.add_nodes_from(teams)

    for t1, t2, _, _ in matches:
        if t1 != t2:
            G.add_edge(t1, t2)

    return G


def remove_random_edges(matches: List[Match], removal_ratio: float, rng: random.Random) -> List[Match]:
    if not 0 <= removal_ratio < 1:
        raise ValueError("removal_ratio must be in [0, 1).")

    n_remove = int(round(len(matches) * removal_ratio))

    if n_remove == 0:
        return list(matches)

    remove_indices = set(rng.sample(range(len(matches)), n_remove))

    return [
        match for idx, match in enumerate(matches)
        if idx not in remove_indices
    ]


def graph_metrics(G: nx.Graph) -> dict:
    n_nodes = G.number_of_nodes()
    n_edges = G.number_of_edges()

    if n_nodes == 0:
        return {
            "n_nodes": 0,
            "n_edges": 0,
            "avg_degree": 0.0,
            "density": 0.0,
            "is_connected": False,
            "n_components": 0,
            "largest_component_size": 0,
            "largest_component_ratio": 0.0,
        }

    avg_degree = (2 * n_edges / n_nodes) if n_nodes else 0.0
    density = nx.density(G)

    if n_nodes == 1:
        is_connected = True
        components = [set(G.nodes)]
    else:
        is_connected = nx.is_connected(G)
        components = list(nx.connected_components(G))

    largest_component_size = max((len(c) for c in components), default=0)
    largest_component_ratio = largest_component_size / n_nodes if n_nodes else 0.0

    return {
        "n_nodes": n_nodes,
        "n_edges": n_edges,
        "avg_degree": avg_degree,
        "density": density,
        "is_connected": is_connected,
        "n_components": len(components),
        "largest_component_size": largest_component_size,
        "largest_component_ratio": largest_component_ratio,
    }


def extract_year(path: Path, explicit_year: Optional[str] = None) -> str:
    if explicit_year is not None:
        return str(explicit_year)

    text = str(path)
    years = re.findall(r"(20\d{2})", text)
    if years:
        return years[-1]

    return path.stem


def analyse_file(
    input_path: Path,
    year: str,
    removal_ratios: List[float],
    n_runs: int,
    seed: int,
) -> pd.DataFrame:
    teams, matches = read_merged_txt(input_path)

    rows = []
    rng = random.Random(seed)

    for removal_ratio in removal_ratios:
        for run in range(n_runs):
            if removal_ratio == 0:
                reduced_matches = list(matches)
            else:
                reduced_matches = remove_random_edges(matches, removal_ratio, rng)

            G = build_graph(teams, reduced_matches)
            metrics = graph_metrics(G)

            rows.append({
                "year": year,
                "input_file": str(input_path),
                "run": run,
                "removal_ratio": removal_ratio,
                **metrics,
            })

    return pd.DataFrame(rows)


def find_olympiad_merged_files(project_root: Path) -> List[Path]:
    patterns = [
        "chess/chess_olympiad_*/merged.txt",
        "chess/olympiad_*/merged.txt",
        "chess/*olympiad*/merged.txt",
    ]

    files = []
    for pattern in patterns:
        files.extend(project_root.glob(pattern))

    return sorted(set(files))


def parse_ratios(text: str) -> List[float]:
    return [float(x.strip()) for x in text.split(",") if x.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=None, help="Path to one merged.txt file.")
    parser.add_argument("--year", type=str, default=None, help="Year label for a single input.")
    parser.add_argument("--all-olympiads", action="store_true", help="Find all olympiad merged.txt files.")
    parser.add_argument("--project-root", type=Path, default=Path("."), help="Project root.")
    parser.add_argument("--ratios", type=str, default="0,0.1,0.2,0.3,0.4,0.5")
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("statistics/graph/results/graph_missing_results.csv"),
    )

    args = parser.parse_args()

    removal_ratios = parse_ratios(args.ratios)

    if args.all_olympiads:
        input_files = find_olympiad_merged_files(args.project_root)
        if not input_files:
            raise FileNotFoundError("No olympiad merged.txt files found.")
    elif args.input is not None:
        input_files = [args.input]
    else:
        raise ValueError("Use either --input or --all-olympiads.")

    frames = []

    for idx, input_path in enumerate(input_files):
        year = extract_year(input_path, explicit_year=args.year if len(input_files) == 1 else None)
        print(f"Analysing {year}: {input_path}")

        df = analyse_file(
            input_path=input_path,
            year=year,
            removal_ratios=removal_ratios,
            n_runs=args.runs,
            seed=args.seed + idx * 10000,
        )
        frames.append(df)

    result = pd.concat(frames, ignore_index=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)

    print(f"\nSaved: {args.output}")
    print(result.head())


if __name__ == "__main__":
    main()
