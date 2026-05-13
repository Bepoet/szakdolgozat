import pandas as pd
from pathlib import Path

folder = Path("chess/chess_olympiad_2008/leave_one_round_out")


def read_llsm_csv(path):
    # Megkeressük, hol kezdődik a valódi táblázat
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("helyezes,csapatkod,llsm_suly"):
            header_idx = i
            break

    if header_idx is None:
        raise ValueError(f"Nincs rangsor fejléc ebben a fájlban: {path}")

    df = pd.read_csv(path, skiprows=header_idx)

    df = df[["helyezes", "csapatkod"]].copy()
    df.columns = ["rank", "team"]

    return df


full = read_llsm_csv(folder / "llsm_full.csv")
full = full.rename(columns={"rank": "full"})

result = full.copy()

round_files = sorted(folder.glob("llsm_without_round_*.csv"))

for i, f in enumerate(round_files, start=1):
    df = read_llsm_csv(f)
    df = df.rename(columns={"rank": f"without_r{i}"})

    result = result.merge(df, on="team", how="left")


result = result.sort_values("full")


cols = ["full", "team"] + [c for c in result.columns if c not in ["full", "team"]]
result = result[cols]

out_path = folder / "loro_all_in_one.csv"
result.to_csv(out_path, index=False)

print(f"Kész: {out_path}")
print(result.head())

for f in folder.glob("merged_*.txt"):
    f.unlink()

print("Köztes merged fájlok törölve.")