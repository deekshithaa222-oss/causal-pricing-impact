"""Show why a simple before/after pricing analysis is misleading."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from did_analysis import classic_did


DATA_PATH = Path("data/panel_data.csv")
OUTPUT_PATH = Path("analysis/naive_vs_did.png")


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    treated = df[df["treated"] == 1]
    naive = treated.loc[treated["post"] == 1, "revenue"].mean() - treated.loc[treated["post"] == 0, "revenue"].mean()
    did = classic_did(df)

    comparison = pd.DataFrame(
        {
            "method": ["Naive before/after", "Difference-in-Differences"],
            "estimate": [naive, did],
        }
    )
    print(comparison.to_string(index=False, formatters={"estimate": "${:,.2f}".format}))
    print(
        "\nThe naive result confounds pricing impact with market growth, seasonality, and the competitor promotion shock."
    )

    plt.figure(figsize=(8, 5))
    colors = ["#b85645", "#2f6f73"]
    plt.bar(comparison["method"], comparison["estimate"], color=colors)
    plt.title("Naive Before/After Overstates Causal Pricing Lift")
    plt.ylabel("Estimated revenue lift per segment-week")
    plt.xticks(rotation=8)
    plt.tight_layout()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PATH, dpi=160)
    print(f"Wrote comparison chart to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
