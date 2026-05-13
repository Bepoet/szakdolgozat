import os
import glob
import argparse
import pandas as pd
from scipy.stats import kendalltau, spearmanr


SCHEMES = ["A", "B", "C", "D"]


def process_file(path):
    year = os.path.basename(path)[:4]

    df = pd.read_csv(path)

    rows = []

    for points, group in df.groupby("points"):

        if len(group) < 3:
            continue

        official = group["official_rank"]

        for scheme in SCHEMES:
            hybrid_col = f"hybrid_{scheme}"

            hybrid = group[hybrid_col]

            kendall, _ = kendalltau(
                official,
                hybrid
            )

            spearman, _ = spearmanr(
                official,
                hybrid
            )

            rows.append({
                "year": year,
                "points": points,
                "size": len(group),
                "scheme": scheme,
                "kendall": kendall,
                "spearman": spearman,
            })

    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input-dir",
        required=True
    )

    parser.add_argument(
        "--output",
        default="local_correlations_olympiad.csv"
    )

    args = parser.parse_args()

    files = sorted(
        glob.glob(
            os.path.join(
                args.input_dir,
                "*_hybrid_ranking.csv"
            )
        )
    )

    dfs = []

    for path in files:
        dfs.append(process_file(path))

    result = pd.concat(dfs, ignore_index=True)

    result.to_csv(
        args.output,
        index=False
    )

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()