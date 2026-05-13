import pandas as pd

# CSV beolvasása
df = pd.read_csv("rank_comparison_all_years.csv")

# Súlyozásonkénti átlagos rangeltérés
mean_rank_diff = (
    df.groupby("weight")["mean_abs_diff"]
    .mean()
    .reset_index()
)

# Kerekítés
mean_rank_diff["mean_abs_diff"] = mean_rank_diff["mean_abs_diff"].round(3)

print("\n=== ÁTLAGOS RANGELTÉRÉS SÚLYOZÁSONKÉNT ===\n")
print(mean_rank_diff)

# --- LaTeX tábla generálás ---

latex = []
latex.append(r"\begin{table}[h!]")
latex.append(r"\centering")
latex.append(r"\caption{Átlagos rangeltérés súlyozásonként}")
latex.append(r"\label{tab:mean_rank_diff}")
latex.append(r"\begin{tabular}{lc}")
latex.append(r"\hline")
latex.append(r"Súlyozás & Átlagos rangeltérés \\")
latex.append(r"\hline")

for _, row in mean_rank_diff.iterrows():
    latex.append(
        f"{row['weight']} & {row['mean_abs_diff']:.3f} \\\\"
    )

latex.append(r"\hline")
latex.append(r"\end{tabular}")
latex.append(r"\end{table}")

latex_output = "\n".join(latex)

print("\n=== LATEX TÁBLA ===\n")
print(latex_output)