#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path
from collections import Counter

MIN_GAMES = 8


def read_matches(path):
    matches = []

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            t1, t2, s1, s2 = [x.strip() for x in line.split(",")]
            float(s1)
            float(s2)

            matches.append((t1, t2, s1, s2))

    return matches


def write_merged(output_file, teams, matches):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(f"{len(teams)}\n")
        f.write(",".join(sorted(teams)) + "\n\n")

        for t1, t2, s1, s2 in matches:
            f.write(f"{t1},{t2},{s1},{s2}\n")


def main():
    if len(sys.argv) < 4:
        print("Használat:")
        print("  python loro/merge_loro_filtered.py output.txt omit_index round*.txt")
        print("")
        print("omit_index:")
        print("  -1 = teljes adat")
        print("   0 = első forduló kihagyása")
        print("   1 = második forduló kihagyása")
        sys.exit(1)

    output_file = Path(sys.argv[1])
    omit_index = int(sys.argv[2])
    round_files = [Path(x) for x in sys.argv[3:]]

    all_rounds = [read_matches(p) for p in round_files]

    # valid csapatok a teljes verseny alapján
    counts = Counter()
    for round_matches in all_rounds:
        for t1, t2, s1, s2 in round_matches:
            counts[t1] += 1
            counts[t2] += 1

    valid_teams = {team for team, c in counts.items() if c >= MIN_GAMES}

    selected_matches = []

    for idx, round_matches in enumerate(all_rounds):
        if idx == omit_index:
            continue

        for t1, t2, s1, s2 in round_matches:
            if t1 in valid_teams and t2 in valid_teams:
                selected_matches.append((t1, t2, s1, s2))

    write_merged(output_file, valid_teams, selected_matches)

    print(f"Kész: {output_file}")
    print(f"Valid csapatok száma: {len(valid_teams)}")
    print(f"Meccsek száma: {len(selected_matches)}")


if __name__ == "__main__":
    main()