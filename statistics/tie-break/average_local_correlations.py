import argparse
import pandas as pd


SCHEME_ORDER = ["A", "B", "C", "D"]


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        required=True
    )

    parser.add_argument(
        "--overall-output",
        default="local_correlations_olympiad_avg.csv"
    )

    parser.add_argument(
        "--yearly-output",
        default="local_correlations_olympiad_by_year.csv"
    )

    args = parser.parse_args()

    df = pd.read_csv(args.input)

    # -------------------------------------------------
    # ÖSSZESÍTETT ÁTLAG
    # -------------------------------------------------

    overall = (
        df.groupby("scheme")[["kendall", "spearman"]]
        .mean()
        .reset_index()
    )

    overall["scheme"] = pd.Categorical(
        overall["scheme"],
        categories=SCHEME_ORDER,
        ordered=True
    )

    overall = overall.sort_values("scheme")

    overall["kendall"] = overall["kendall"].round(4)
    overall["spearman"] = overall["spearman"].round(4)

    # -------------------------------------------------
    # ÉVENKÉNTI ÁTLAG
    # -------------------------------------------------

    yearly = (
        df.groupby(["year", "scheme"])[["kendall", "spearman"]]
        .mean()
        .reset_index()
    )

    yearly["scheme"] = pd.Categorical(
        yearly["scheme"],
        categories=SCHEME_ORDER,
        ordered=True
    )

    yearly = yearly.sort_values(
        by=["year", "scheme"]
    )

    yearly["kendall"] = yearly["kendall"].round(4)
    yearly["spearman"] = yearly["spearman"].round(4)

    # -------------------------------------------------
    # Mentés
    # -------------------------------------------------

    overall.to_csv(
        args.overall_output,
        index=False
    )

    yearly.to_csv(
        args.yearly_output,
        index=False
    )

    # -------------------------------------------------
    # Console output
    # -------------------------------------------------

    print("\n=== OVERALL ===")
    print(overall)

    print("\n=== YEARLY ===")
    print(yearly)

    print(f"\nSaved: {args.overall_output}")
    print(f"Saved: {args.yearly_output}")


if __name__ == "__main__":
    main()