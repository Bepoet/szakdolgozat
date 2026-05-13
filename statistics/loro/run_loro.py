#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import subprocess
from pathlib import Path


def run_command(cmd):
    print("Futtatás:", " ".join(str(x) for x in cmd))
    subprocess.run(cmd, check=True)


def main():
    if len(sys.argv) != 3:
        print("Használat:")
        print("  python loro/run_loro.py chess/chess_olympiad_2024 weight_for_LLSM/chess_weight_c.txt")
        sys.exit(1)

    round_folder = Path(sys.argv[1])
    weight_file = Path(sys.argv[2])

    round_files = sorted(round_folder.glob("chessResultsList*.txt"))

    if not round_files:
        raise FileNotFoundError(f"Nincs fordulófájl ebben a mappában: {round_folder}")

    output_dir = round_folder / "leave_one_round_out"
    output_dir.mkdir(exist_ok=True)

    # Teljes adat
    full_merged = output_dir / "merged_full.txt"
    full_csv = output_dir / "llsm_full.csv"

    run_command([
        "python", "loro/merge_loro.py",
        str(full_merged),
        "-1",
        *map(str, round_files)
    ])

    run_command([
        "python", "main.py",
        str(full_merged),
        str(weight_file),
        str(full_csv)
    ])

    # Leave-one-round-out
    for i, omitted_file in enumerate(round_files, start=1):
        merged_out = output_dir / f"merged_without_round_{i}.txt"
        csv_out = output_dir / f"llsm_without_round_{i}.csv"

        run_command([
            "python", "loro/merge_loro.py",
            str(merged_out),
            str(i - 1),
            *map(str, round_files)
        ])

        run_command([
            "python", "main.py",
            str(merged_out),
            str(weight_file),
            str(csv_out)
        ])

    print(f"\nKész. Eredmények itt: {output_dir}")

if __name__ == "__main__":
    main()