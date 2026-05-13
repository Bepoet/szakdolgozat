import argparse
import pandas as pd
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        required=True,
        help="local_correlations_olympiad_avg.csv"
    )

    parser.add_argument(
        "--output",
        default="average_local_kendall.png"
    )

    args = parser.parse_args()

    # ---------------------------------------
    # Adatok betöltése
    # ---------------------------------------

    df = pd.read_csv(args.input)

    # Fix sorrend
    scheme_order = ["A", "B", "C", "D"]

    df["scheme"] = pd.Categorical(
        df["scheme"],
        categories=scheme_order,
        ordered=True
    )

    df = df.sort_values("scheme")

    # ---------------------------------------
    # Plot
    # ---------------------------------------

    plt.figure(figsize=(7, 5))

    bars = plt.bar(
        df["scheme"],
        df["kendall"]
    )

    # Értékek kiírása az oszlopokra
    for bar, value in zip(bars, df["kendall"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.01,
            f"{value:.3f}",
            ha="center"
        )

    plt.ylim(0, 1)

    plt.xlabel("LLSM súlyozási séma")
    plt.ylabel("Átlagos lokális Kendall-korreláció")

    plt.title(
        "Átlagos lokális Kendall-korreláció\n"
        "pontazonos csoportokon belül"
    )

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.5
    )

    plt.tight_layout()

    # ---------------------------------------
    # Mentés
    # ---------------------------------------

    plt.savefig(
        args.output,
        dpi=300,
        bbox_inches="tight"
    )

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()