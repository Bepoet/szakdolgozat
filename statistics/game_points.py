from pathlib import Path
from collections import Counter
import csv

folder = Path("chess/chess_olympiad_2024")
counts = Counter()

def fmt(x):
    return str(int(x)) if x.is_integer() else str(x)

for file in folder.glob("*.txt"):
    with open(file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split(",")
            if len(parts) < 4:
                continue

            x = float(parts[2])
            y = float(parts[3])

            winner_points = max(x, y)

            counts[winner_points] += 1

print(folder.name)

for value in sorted(counts):
    print(f"{fmt(value)}: {counts[value]} db")

    output_file = folder / "match_stats.csv"

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        # fejléc
        writer.writerow(["pontszam", "darab"])

        for value in sorted(counts):
            writer.writerow([value, counts[value]])

    print(f"Kimentve: {output_file}")