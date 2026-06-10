"""Simulate advertiser-segment revenue panel data for pricing policy analysis."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


TREATED_SEGMENTS = {"enterprise_search", "retail_display", "travel_video"}


def simulate_panel(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    segments = [
        "enterprise_search",
        "retail_display",
        "travel_video",
        "finance_search",
        "auto_display",
        "gaming_video",
        "health_search",
        "local_services",
        "marketplace_display",
        "education_video",
    ]
    base_revenue = {
        "enterprise_search": 128_000,
        "retail_display": 96_000,
        "travel_video": 88_000,
        "finance_search": 123_000,
        "auto_display": 92_000,
        "gaming_video": 81_000,
        "health_search": 108_000,
        "local_services": 73_000,
        "marketplace_display": 99_000,
        "education_video": 68_000,
    }
    trend = {
        "enterprise_search": 1_650,
        "retail_display": 1_300,
        "travel_video": 1_150,
        "finance_search": 1_500,
        "auto_display": 1_050,
        "gaming_video": 900,
        "health_search": 1_250,
        "local_services": 750,
        "marketplace_display": 1_100,
        "education_video": 700,
    }

    rows: list[dict[str, float | int | str | bool]] = []
    for segment in segments:
        for week in range(1, 21):
            treated = segment in TREATED_SEGMENTS
            post = week >= 10
            seasonality = 5_500 * np.sin((week / 20) * 2 * np.pi)
            competitor_shock = -9_500 if 13 <= week <= 15 else 0
            market_growth = 950 * week
            segment_noise = rng.normal(0, 3_200)
            pricing_lift = 11_000 if treated and post else 0
            adoption_ramp = max(0, week - 9) * 650 if treated and post else 0

            revenue = (
                base_revenue[segment]
                + trend[segment] * week
                + market_growth
                + seasonality
                + competitor_shock
                + pricing_lift
                + adoption_ramp
                + segment_noise
            )
            impressions = rng.normal(1_800_000, 110_000) + week * 8_500
            rpm = revenue / impressions * 1_000

            rows.append(
                {
                    "segment": segment,
                    "week": week,
                    "treated": int(treated),
                    "post": int(post),
                    "pricing_policy_active": int(treated and post),
                    "competitor_promo": int(13 <= week <= 15),
                    "seasonality_index": round(seasonality / 5_500, 4),
                    "impressions": round(impressions),
                    "revenue": round(revenue, 2),
                    "rpm": round(rpm, 4),
                }
            )

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic pricing policy panel data.")
    parser.add_argument("--output", default="data/panel_data.csv")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = simulate_panel(seed=args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False)
    treated_count = df.loc[df["treated"] == 1, "segment"].nunique()
    control_count = df.loc[df["treated"] == 0, "segment"].nunique()
    print(f"Wrote {len(df)} rows to {output}")
    print(f"Treated segments: {treated_count} | Control segments: {control_count}")


if __name__ == "__main__":
    main()
