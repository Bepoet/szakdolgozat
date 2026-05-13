import os
import re
import glob
import argparse
import pandas as pd


def extract_year(path):
    m = re.search(r"(20\d{2})", os.path.basename(path))
    return m.group(1) if m else "unknown"


def get_columns_for_year(year):
    """
    2022 és 2024 eltérő ChessResults export szerkezetet használ.
    """

    if year == "2022":
        return {
            "official_rank": 0,
            "name": 4,
            "team_code": 5,
            "points": 10,
            "A": (15, 16),
            "B": (19, 20),
            "C": (23, 24),
            "D": (27, 28),
        }

    if year == "2024":
        return {
            "official_rank": 0,
            "name": 4,
            "team_code": 2,
            "points": 9,
            "A": (14, 15),
            "B": (18, 19),
            "C": (22, 23),
            "D": (26, 27),
        }

    raise ValueError(f"Ez a script csak 2022 és 2024 fájlokra készült. Év: {year}")


def load_official(df, cols):
    official = pd.DataFrame({
        "name": df.iloc[:, cols["name"]].astype(str).str.strip(),
        "team_code": df.iloc[:, cols["team_code"]].astype(str).str.strip(),
        "points": pd.to_numeric(df.iloc[:, cols["points"]], errors="coerce"),
        "official_rank": pd.to_numeric(df.iloc[:, cols["official_rank"]], errors="coerce"),
    })

    official = official.dropna(subset=["official_rank", "points"])
    official["official_rank"] = official["official_rank"].astype(int)

    return official


def load_llsm(df, cols, label):
    rank_col, code_col = cols[label]

    llsm = pd.DataFrame({
        "team_code": df.iloc[:, code_col].astype(str).str.strip(),
        f"{label}_llsm_rank": pd.to_numeric(df.iloc[:, rank_col], errors="coerce"),

        # Ha később kell az LLSM súly is:
        # f"{label}_llsm_score": pd.to_numeric(df.iloc[:, rank_col + 2], errors="coerce"),
    })

    llsm = llsm.dropna(subset=[f"{label}_llsm_rank"])
    llsm[f"{label}_llsm_rank"] = llsm[f"{label}_llsm_rank"].astype(int)

    return llsm


def add_hybrid_rank(df, label):
    rank_col = f"{label}_llsm_rank"
    hybrid_col = f"hybrid_{label}"

    tmp = df.sort_values(
        by=["points", rank_col, "official_rank"],
        ascending=[False, True, True]
    ).reset_index(drop=True)

    tmp[hybrid_col] = range(1, len(tmp) + 1)

    return tmp[["team_code", hybrid_col]]


def process_file(path, outdir):
    year = extract_year(path)
    cols = get_columns_for_year(year)

    df = pd.read_excel(path, header=4)

    result = load_official(df, cols)

    for label in ["A", "B", "C", "D"]:
        llsm = load_llsm(df, cols, label)

        result = result.merge(
            llsm,
            on="team_code",
            how="left"
        )

        missing = result[f"{label}_llsm_rank"].isna().sum()
        if missing:
            print(f"WARNING {year} {label}: {missing} hiányzó LLSM rank")

    for label in ["A", "B", "C", "D"]:
        hybrid = add_hybrid_rank(result, label)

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

    output.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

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

    selected_files = [
        f for f in files
        if extract_year(f) in ["2022", "2024"]
    ]

    if not selected_files:
        raise FileNotFoundError("Nem találtam 2022_final.xlsx vagy 2024_final.xlsx fájlt.")

    for path in selected_files:
        process_file(path, args.outdir)


if __name__ == "__main__":
    main()