import os
import argparse
import pandas as pd
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_file")
    parser.add_argument(
        "-o",
        "--outdir",
        default="simple_rank_plots",
    )

    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    df = pd.read_csv(args.csv_file)

    # =========================
    # KENDALL VS YEAR
    # =========================

    plt.figure(figsize=(10, 6))

    for weight in sorted(df["weight"].unique()):
        sub = df[df["weight"] == weight].sort_values("year")

        plt.plot(
            sub["year"],
            sub["kendall_tau"],
            marker="o",
            linewidth=2,
            label=weight,
        )

    plt.xlabel("Év", fontsize=14)
    plt.ylabel("Kendall tau", fontsize=14)
    plt.title("Kendall tau évenként", fontsize=20)

    plt.grid(True, alpha=0.3)
    plt.legend(title="Súly")

    plt.tight_layout()

    plt.savefig(
        os.path.join(args.outdir, "kendall_vs_year.png"),
        dpi=300,
    )

    plt.close()

    # =========================
    # SPEARMAN VS YEAR
    # =========================

    plt.figure(figsize=(10, 6))

    for weight in sorted(df["weight"].unique()):
        sub = df[df["weight"] == weight].sort_values("year")

        plt.plot(
            sub["year"],
            sub["spearman_rho"],
            marker="o",
            linewidth=2,
            label=weight,
        )

    plt.xlabel("Év", fontsize=14)
    plt.ylabel("Spearman rho", fontsize=14)
    plt.title("Spearman rho évenként", fontsize=20)

    plt.grid(True, alpha=0.3)
    plt.legend(title="Súly")

    plt.tight_layout()

    plt.savefig(
        os.path.join(args.outdir, "spearman_vs_year.png"),
        dpi=300,
    )

    plt.close()

    # =========================
    # AVG KENDALL BY WEIGHT
    # =========================

    avg_weight_k = (
        df.groupby("weight")["kendall_tau"]
        .mean()
        .reset_index()
    )

    plt.figure(figsize=(10, 6))

    bars = plt.bar(
        avg_weight_k["weight"],
        avg_weight_k["kendall_tau"],
    )

    for bar, val in zip(bars, avg_weight_k["kendall_tau"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.002,
            f"{val:.4f}",
            ha="center",
            fontsize=14,
        )

    plt.title("Átlagos Kendall súlyozásonként", fontsize=20)
    plt.xlabel("weight", fontsize=14)
    plt.ylabel("Átlag Kendall tau", fontsize=16)

    plt.ylim(0, 0.9)

    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        os.path.join(args.outdir, "avg_kendall_by_weight.png"),
        dpi=300,
    )

    plt.close()

    # =========================
    # AVG SPEARMAN BY WEIGHT
    # =========================

    avg_weight_s = (
        df.groupby("weight")["spearman_rho"]
        .mean()
        .reset_index()
    )

    plt.figure(figsize=(10, 6))

    bars = plt.bar(
        avg_weight_s["weight"],
        avg_weight_s["spearman_rho"],
    )

    for bar, val in zip(bars, avg_weight_s["spearman_rho"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.002,
            f"{val:.4f}",
            ha="center",
            fontsize=14,
        )

    plt.title("Átlagos Spearman súlyozásonként", fontsize=20)
    plt.xlabel("weight", fontsize=14)
    plt.ylabel("Átlag Spearman rho", fontsize=16)

    plt.ylim(0, 1.0)

    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        os.path.join(args.outdir, "avg_spearman_by_weight.png"),
        dpi=300,
    )

    plt.close()

    print(f"Plots saved to: {args.outdir}")


if __name__ == "__main__":
    main()
