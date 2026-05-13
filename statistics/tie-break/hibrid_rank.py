import os
import re
import glob
import argparse
import pandas as pd


def extract_year(path):
    m = re.search(r"(20\d{2})", os.path.basename(path))
    return m.group(1) if m else "unknown"


def load_official(df):
    official = pd.DataFrame({
        "name": df.iloc[:, 3].astype(str).str.strip(),
        "team_code": df.iloc[:, 4].astype(str).str.strip(),
        "points": pd.to_numeric(df.iloc[:, 9], errors="coerce"),
        "official_rank": pd.to_numeric(df.iloc[:, 0], errors="coerce"),
    })

    official = official.dropna(subset=["official_rank", "points"])
    official["official_rank"] = official["official_rank"].astype(int)

    return official


def load_llsm_block(df, rank_col, code_col, score_col, label):
    llsm = pd.DataFrame({
        "team_code": df.iloc[:, code_col].astype(str).str.strip(),
        f"{label}_llsm_rank": pd.to_numeric(df.iloc[:, rank_col], errors="coerce"),

        # Ha később kell az LLSM súly is, ezt kommentezd vissza:
        # f"{label}_llsm_score": pd.to_numeric(df.iloc[:, score_col], errors="coerce"),
    })

    llsm = llsm.dropna(subset=[f"{label}_llsm_rank"])
    llsm[f"{label}_llsm_rank"] = llsm[f"{label}_llsm_rank"].astype(int)

    return llsm


def add_hybrid_rank(df, llsm_rank_col, hybrid_col):
    tmp = df.sort_values(
        by=["points", llsm_rank_col, "official_rank"],
        ascending=[False, True, True]
    ).reset_index(drop=True)

    tmp[hybrid_col] = range(1, len(tmp) + 1)

    return tmp[["team_code", hybrid_col]]


def process_file(path, outdir):
    year = extract_year(path)

    df = pd.read_excel(path, header=4)

    result = load_official(df)

    blocks = {
        "A": (14, 15, 16),
        "B": (18, 19, 20),
        "C": (22, 23, 24),
        "D": (26, 27, 28),
    }

    for label, (rank_col, code_col, score_col) in blocks.items():
        llsm = load_llsm_block(df, rank_col, code_col, score_col, label)

        result = result.merge(
            llsm,
            on="team_code",
            how="left"
        )

    for label in ["A", "B", "C", "D"]:
        hybrid = add_hybrid_rank(
            result,
            f"{label}_llsm_rank",
            f"hybrid_{label}"
        )

        result = result.merge(
            hybrid,
            on="team_code",
            how="left"
        )

    output = result[[
        "name",
        "points",
        "official_rank",
        "hybrid_A",
        "hybrid_B",
        "hybrid_C",
        "hybrid_D",
    ]].sort_values("official_rank")

    output_path = os.path.join(outdir, f"{year}_hybrid_ranking.csv")
    output.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"Saved: {output_path}")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input-dir",
        required=True
    )

    parser.add_argument(
        "--outdir",
        default="statistics/tiebreak/hybrid_by_year"
    )

    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    files = sorted(glob.glob(os.path.join(args.input_dir, "*_final.xlsx")))

    if not files:
        raise FileNotFoundError("Nem találtam *_final.xlsx fájlokat.")

    for path in files:
        process_file(path, args.outdir)


if __name__ == "__main__":
    main()