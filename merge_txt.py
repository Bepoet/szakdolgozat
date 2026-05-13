#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import glob
from pathlib import Path


def parse_match_line(line: str):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) != 4:
        raise ValueError(f"Hibás meccssor: {line!r}")

    t1, t2, s1, s2 = parts

    if not t1:
        raise ValueError(f"Hiányzó első csapat: {line!r}")
    if not t2:
        raise ValueError(f"Hiányzó második csapat: {line!r}")

    # validálás: pontszámok legyenek számmá alakíthatók
    float(s1)
    float(s2)

    return t1, t2, s1, s2


def read_round_file(path: Path):
    matches = []

    with path.open("r", encoding="utf-8") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                match = parse_match_line(line)
            except Exception as e:
                raise ValueError(f"{path} / {line_no}. sor hibás: {e}") from e
            matches.append(match)

    return matches


def collect_teams(matches):
    teams = set()

    for t1, t2, s1, s2 in matches:
        teams.add(t1)
        teams.add(t2)

    return sorted(teams)


def merge_round_files(input_files, output_file):
    all_matches = []

    for file_path in input_files:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Hiányzó fájl: {file_path}")
        round_matches = read_round_file(path)
        all_matches.extend(round_matches)

    if not all_matches:
        raise ValueError("Nem található egyetlen meccs sem az input fájlokban.")

    teams = collect_teams(all_matches)

    out = Path(output_file)
    out.parent.mkdir(parents=True, exist_ok=True)

    with out.open("w", encoding="utf-8") as f:
        f.write(f"{len(teams)}\n")
        f.write(",".join(teams) + "\n\n")

        for t1, t2, s1, s2 in all_matches:
            f.write(f"{t1},{t2},{s1},{s2}\n")

    return len(all_matches), len(teams)


def main():
    if len(sys.argv) < 3:
        print("Használat: python merge_txt.py output.txt round*.txt")
        sys.exit(1)

    output_file = sys.argv[1]

    input_files = []
    for pattern in sys.argv[2:]:
        expanded = glob.glob(pattern)
        if not expanded:
            print(f"Figyelem: nincs találat a mintára: {pattern}")
        input_files.extend(expanded)

    if not input_files:
        print("Hiba: nincs feldolgozható input fájl.")
        sys.exit(1)

    input_files = sorted(input_files)

    try:
        match_count, team_count = merge_round_files(input_files, output_file)
        print(f"Kész: {match_count} mérkőzés összefűzve ide: {output_file}")
        print(f"Felismerve {team_count} csapat az inputok alapján.")
    except Exception as e:
        print(f"Hiba: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()