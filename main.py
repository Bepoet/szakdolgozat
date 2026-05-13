#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import math
import csv
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np

Match = Tuple[str, str, float, float, int]
RuleDict = Dict[str, str]


DEFAULT_WEIGHT_FILES = [
    "chess_weight_a.txt",
    "chess_weight_b.txt",
    "chess_weight_c.txt",
    "chess_weight_d.txt",
]


def load_rules(path: str) -> RuleDict:
    rules: RuleDict = {}

    with open(path, "r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()

            if not line or line.startswith("#"):
                continue

            if "=" not in line:
                raise ValueError(
                    f"Hibás szabályfájl-sor a(z) {path} fájlban, {line_no}. sor: {line!r}. "
                    "Elvárt forma: kulcs=érték"
                )

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            if not key:
                raise ValueError(f"Üres kulcs a(z) {path} fájl {line_no}. sorában.")

            rules[key] = value

    if "mode" not in rules:
        raise ValueError(f"A szabályfájl nem tartalmaz 'mode' kulcsot: {path}")

    return rules


def infer_rounds_from_order(matches: List[Tuple[str, str, float, float]]) -> List[Tuple[str, str, float, float, int]]:
    counters: Dict[str, int] = {}
    out: List[Tuple[str, str, float, float, int]] = []

    for t1, t2, s1, s2 in matches:
        r1 = counters.get(t1, 0)
        r2 = counters.get(t2, 0)
        round_idx = max(r1, r2) + 1
        out.append((t1, t2, s1, s2, round_idx))
        counters[t1] = r1 + 1
        counters[t2] = r2 + 1

    return out


def compute_time_weight(age: int, decay_lambda: float) -> float:
    return math.exp(-decay_lambda * age)


def parse_numeric_value(text: str) -> float:
    s = text.strip().replace(",", ".")

    if "/" in s:
        parts = s.split("/")
        if len(parts) != 2:
            raise ValueError(f"Hibás tört formátum: {text!r}")

        num = float(parts[0].strip())
        den = float(parts[1].strip())
        if den == 0:
            raise ValueError(f"Nullával osztás a szabályfájlban: {text!r}")
        return num / den

    return float(s)


def build_result_to_pcm_function(rules: RuleDict) -> Callable[[float, float], float]:
    mode = rules["mode"].strip().lower()

    if mode == "goal_diff_exp":
        beta = float(rules.get("beta", "0.5"))

        def result_to_pcm_value(s1: float, s2: float) -> float:
            return math.exp(beta * (float(s1) - float(s2)))

        return result_to_pcm_value

    if mode == "table":
        table: Dict[float, float] = {}

        for key, value in rules.items():
            if key == "mode":
                continue

            try:
                score_key = round(parse_numeric_value(key), 10)
                mapped_value = parse_numeric_value(value)
            except ValueError as e:
                raise ValueError(
                    "A table mód szabályfájljában minden mode-on kívüli kulcsnak "
                    f"számmá alakíthatónak kell lennie. Hibás bejegyzés: {key}={value}"
                ) from e

            if mapped_value <= 0:
                raise ValueError(f"A táblázatos leképezés értéke pozitív kell legyen: {key}={value}")

            table[score_key] = mapped_value

        if not table:
            raise ValueError("A table módhoz legalább egy score=value leképezés szükséges.")

        def lookup(score: float) -> float:
            s = round(float(score), 10)
            if s not in table:
                available = ", ".join(str(x) for x in sorted(table.keys()))
                raise ValueError(
                    f"Nincs leképezés ehhez az eredményértékhez: {score}. Elérhető értékek: {available}"
                )
            return table[s]

        def result_to_pcm_value(s1: float, s2: float) -> float:
            return lookup(s1)

        return result_to_pcm_value

    raise ValueError(
        f"Ismeretlen mode a szabályfájlban: {mode!r}. Támogatott módok: table, goal_diff_exp"
    )

def read_merged_txt(path: str) -> Tuple[List[str], List[Match]]:
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines()]

    if len(lines) < 2:
        raise ValueError("A merged.txt túl rövid.")

    try:
        n = int(lines[0])
    except ValueError as e:
        raise ValueError(f"Az első sor nem értelmezhető csapatszámként: {lines[0]!r}") from e

    teams = [x.strip() for x in lines[1].split(",") if x.strip()]
    if len(teams) != n:
        raise ValueError(
            f"Az első sor szerinti csapatszám ({n}) nem egyezik a második sorban lévő csapatok számával ({len(teams)})."
        )

    matches: List[Match] = []
    for line_no, line in enumerate(lines[2:], start=3):
        if not line:
            continue
        parts = [x.strip() for x in line.split(",")]
        if len(parts) != 4:
            raise ValueError(f"Hibás meccssor a(z) {line_no}. sorban: {line!r}")
        t1, t2, s1, s2 = parts
        try:
            g1 = float(s1)
            g2 = float(s2)
        except ValueError as e:
            raise ValueError(f"Nem számszerű eredmény a(z) {line_no}. sorban: {line!r}") from e
        matches.append((t1, t2, g1, g2))

    return teams, matches


def canonical_pair(i: int, j: int) -> Tuple[int, int]:
    return (i, j) if i < j else (j, i)


def build_pcm_from_custom_txt(
    path: str,
    result_to_pcm_value: Callable[[float, float], float],
    duplicate_policy: str = "error",
    time_decay_lambda: float = 0.0,
) -> Tuple[np.ndarray, List[str]]:
    teams, matches = read_merged_txt(path)
    n = len(teams)
    team_to_idx = {team: i for i, team in enumerate(teams)}

    C = np.full((n, n), np.nan, dtype=float)
    np.fill_diagonal(C, 1.0)

    matches_with_rounds = infer_rounds_from_order(matches)
    max_round = max(round_idx for _, _, _, _, round_idx in matches_with_rounds)

    pair_values: Dict[Tuple[int, int], List[float]] = {}

    for t1, t2, g1, g2, round_idx in matches_with_rounds:
        if t1 not in team_to_idx:
            raise ValueError(f"Ismeretlen csapatkód a meccsek között: {t1}")
        if t2 not in team_to_idx:
            raise ValueError(f"Ismeretlen csapatkód a meccsek között: {t2}")

        i = team_to_idx[t1]
        j = team_to_idx[t2]
        if i == j:
            continue

        c_base = float(result_to_pcm_value(g1, g2))
        if not np.isfinite(c_base) or c_base <= 0:
            raise ValueError(
                f"A számolt alap PCM-érték nem pozitív véges szám: {t1} vs {t2}, eredmény=({g1}, {g2}), c_base={c_base}"
            )

        age = max_round - round_idx
        time_weight = compute_time_weight(age, time_decay_lambda)
        cij = c_base ** time_weight

        key = canonical_pair(i, j)
        normalized_value = cij if i < j else (1.0 / cij)
        pair_values.setdefault(key, []).append(normalized_value)

    for (i, j), values in pair_values.items():
        if len(values) > 1 and duplicate_policy == "error":
            raise ValueError(f"Duplikált párosítás: {teams[i]} vs {teams[j]} ({len(values)} alkalommal szerepel)")

        if duplicate_policy == "error":
            value = values[0]
        elif duplicate_policy == "average":
            value = float(sum(values) / len(values))
        elif duplicate_policy == "last":
            value = values[-1]
        else:
            raise ValueError(f"Ismeretlen duplicate_policy: {duplicate_policy!r}. Támogatott: error, average, last")

        C[i, j] = value
        C[j, i] = 1.0 / value

    return C, teams


def check_connected(C: np.ndarray) -> bool:
    n = C.shape[0]
    if n == 0:
        return True

    adj = [[] for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j and not np.isnan(C[i, j]):
                adj[i].append(j)

    visited = [False] * n
    stack = [0]
    visited[0] = True

    while stack:
        u = stack.pop()
        for v in adj[u]:
            if not visited[v]:
                visited[v] = True
                stack.append(v)

    return all(visited)


def igmm_llsm_incomplete(C: np.ndarray) -> np.ndarray:
    n = C.shape[0]
    if C.shape[0] != C.shape[1]:
        raise ValueError("A PCM mátrixnak négyzetesnek kell lennie.")
    if not check_connected(C):
        raise ValueError("Az összehasonlítási gráf nem összefüggő, az LLSM nem egyértelmű.")

    known = ~np.isnan(C)
    np.fill_diagonal(known, False)

    r = np.zeros(n, dtype=float)
    for i in range(n):
        for j in range(n):
            if i != j and known[i, j]:
                r[i] += math.log(C[i, j])

    M = np.zeros((n, n), dtype=float)
    for i in range(n):
        degree_i = 0
        for j in range(n):
            if i != j and known[i, j]:
                degree_i += 1
                M[i, j] = -1.0
        M[i, i] = float(degree_i)

    A = M[:-1, :-1]
    b = r[:-1]
    x_reduced = np.linalg.solve(A, b)

    x = np.zeros(n, dtype=float)
    x[:-1] = x_reduced
    x[-1] = 0.0

    w = np.exp(x)
    w = w / np.sum(w)
    return w


def ranking_rows(teams: List[str], weights: np.ndarray) -> List[Tuple[int, str, float]]:
    ranking_idx = np.argsort(-weights)
    rows: List[Tuple[int, str, float]] = []
    for rank, idx in enumerate(ranking_idx, start=1):
        rows.append((rank, teams[idx], float(weights[idx])))
    return rows


def print_ranking(teams: List[str], weights: np.ndarray, label: str) -> None:
    print(f"\nLLSM rangsor - {label}:\n")
    for rank, team, weight in ranking_rows(teams, weights):
        print(f"{rank:3d}. {team:<20} {weight:.12f}")


def save_separate_rankings_csv(path: str, results: List[Dict[str, object]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)

        first_block = True
        for result in results:
            if not first_block:
                writer.writerow([])
            first_block = False

            writer.writerow([f"rules_file={result['rules_file']}"])
            writer.writerow([f"mode={result['mode']}"])
            writer.writerow([f"teams={result['teams_count']}"])
            writer.writerow([f"edges={result['edges']}"])
            writer.writerow(["helyezes", "csapatkod", "llsm_suly"])

            for rank, team, weight in result["rows"]:
                writer.writerow([rank, team, f"{weight:.12f}"])


def resolve_weight_files(base_dir: Path) -> List[Path]:
    weight_dir = base_dir / "weight_for_LLSM"
    files = [weight_dir / name for name in DEFAULT_WEIGHT_FILES]
    missing = [str(p) for p in files if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "Hiányzó súlyfájl(ok) a weight_for_LLSM mappában: " + ", ".join(missing)
        )
    return files


def run_one(input_path: str, rules_path: str, duplicate_policy: str, time_decay_lambda: float) -> Dict[str, object]:
    rules = load_rules(rules_path)
    result_to_pcm_value = build_result_to_pcm_function(rules)

    C, teams = build_pcm_from_custom_txt(
        input_path,
        result_to_pcm_value=result_to_pcm_value,
        duplicate_policy=duplicate_policy,
        time_decay_lambda=time_decay_lambda,
    )

    weights = igmm_llsm_incomplete(C)
    known_pairs_directed = int(np.sum(~np.isnan(C)) - len(teams))
    known_pairs_undirected = known_pairs_directed // 2

    return {
        "rules_file": Path(rules_path).name,
        "mode": rules["mode"],
        "teams_count": len(teams),
        "edges": known_pairs_undirected,
        "teams": teams,
        "weights": weights,
        "rows": ranking_rows(teams, weights),
    }


def print_usage() -> None:
    print("Használat:")
    print("  python main_compare_csv.py merged.txt rules.txt")
    print("  python main_compare_csv.py merged.txt rules.txt output.csv")
    print("  python main_compare_csv.py merged.txt rules.txt output.csv duplicate_policy")
    print("  python main_compare_csv.py merged.txt rules.txt output.csv duplicate_policy time_decay_lambda")
    print("")
    print("Több súlyfájl egyszerre:")
    print("  python main_compare_csv.py merged.txt all")
    print("  python main_compare_csv.py merged.txt all output.csv")
    print("  python main_compare_csv.py merged.txt all output.csv duplicate_policy")
    print("  python main_compare_csv.py merged.txt all output.csv duplicate_policy time_decay_lambda")
    print("")
    print("Az 'all' mód a script melletti weight_for_LLSM mappából olvassa:")
    for name in DEFAULT_WEIGHT_FILES:
        print(f"  - {name}")


def main() -> None:
    if len(sys.argv) not in (3, 4, 5, 6):
        print_usage()
        sys.exit(1)

    input_path = sys.argv[1]
    rules_arg = sys.argv[2]
    output_csv = sys.argv[3] if len(sys.argv) >= 4 else None
    duplicate_policy = sys.argv[4] if len(sys.argv) >= 5 else "error"
    time_decay_lambda = float(sys.argv[5]) if len(sys.argv) == 6 else 0.0

    try:
        if not Path(input_path).exists():
            raise FileNotFoundError(f"Hiányzó input fájl: {input_path}")

        if rules_arg != "all" and not Path(rules_arg).exists():
            raise FileNotFoundError(f"Hiányzó szabályfájl: {rules_arg}")

        if rules_arg == "all":
            base_dir = Path(__file__).resolve().parent
            rule_files = resolve_weight_files(base_dir)
            results = [run_one(input_path, str(rule_path), duplicate_policy, time_decay_lambda) for rule_path in rule_files]

            for result in results:
                print_ranking(result["teams"], result["weights"], result["rules_file"])

            if output_csv is not None:
                save_separate_rankings_csv(output_csv, results)
                print(f"\nCSV mentve ide: {output_csv}")
        else:
            result = run_one(input_path, rules_arg, duplicate_policy, time_decay_lambda)
            print_ranking(result["teams"], result["weights"], result["rules_file"])

            if output_csv is not None:
                save_separate_rankings_csv(output_csv, [result])
                print(f"\nCSV mentve ide: {output_csv}")

    except Exception as e:
        print(f"Hiba: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()