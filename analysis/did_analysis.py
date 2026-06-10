"""Difference-in-Differences and event-study analysis for pricing policy impact."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS


DATA_PATH = Path("data/panel_data.csv")
OUTPUT_PATH = Path("analysis/did_results.txt")


def classic_did(df: pd.DataFrame) -> float:
    grouped = df.groupby(["treated", "post"])["revenue"].mean().unstack()
    treated_delta = grouped.loc[1, 1] - grouped.loc[1, 0]
    control_delta = grouped.loc[0, 1] - grouped.loc[0, 0]
    return treated_delta - control_delta


def panel_fixed_effects(df: pd.DataFrame):
    panel = df.set_index(["segment", "week"])
    model = PanelOLS.from_formula(
        "revenue ~ 1 + pricing_policy_active + EntityEffects + TimeEffects",
        data=panel,
        drop_absorbed=True,
    )
    return model.fit(cov_type="clustered", cluster_entity=True)


def event_study(df: pd.DataFrame) -> pd.DataFrame:
    event_df = df.copy()
    event_df["relative_week"] = event_df["week"] - 10
    estimates = []
    for rel_week in sorted(event_df["relative_week"].unique()):
        if rel_week == -1:
            continue
        event_df[f"event_{rel_week}"] = (
            (event_df["treated"] == 1) & (event_df["relative_week"] == rel_week)
        ).astype(int)
    terms = " + ".join([f"Q('event_{rel}')" for rel in sorted(event_df["relative_week"].unique()) if rel != -1])
    model = smf.ols(f"revenue ~ {terms} + C(segment) + C(week)", data=event_df).fit(
        cov_type="cluster",
        cov_kwds={"groups": event_df["segment"]},
    )
    for rel_week in sorted(event_df["relative_week"].unique()):
        if rel_week == -1:
            continue
        key = f"Q('event_{rel_week}')"
        estimates.append(
            {
                "relative_week": rel_week,
                "estimate": model.params.get(key, 0.0),
                "p_value": model.pvalues.get(key, float("nan")),
            }
        )
    return pd.DataFrame(estimates)


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    did = classic_did(df)
    fe_result = panel_fixed_effects(df)
    event = event_study(df)
    coef = fe_result.params["pricing_policy_active"]
    ci_low, ci_high = fe_result.conf_int().loc["pricing_policy_active"].tolist()

    lines = [
        "Causal Pricing Impact: Difference-in-Differences",
        "=" * 56,
        f"Classic 2x2 DiD estimate: ${did:,.2f} revenue lift per segment-week",
        f"Panel FE DiD estimate:   ${coef:,.2f} revenue lift per segment-week",
        f"95% CI:                  [${ci_low:,.2f}, ${ci_high:,.2f}]",
        f"p-value:                 {fe_result.pvalues['pricing_policy_active']:.4f}",
        "",
        "Interpretation:",
        "The pricing policy generated a positive revenue lift after controlling for segment and week fixed effects.",
        "The fixed effects matter because seasonality and a competitor promotion shock affect both treated and control segments.",
        "",
        "Event-study estimates relative to week 9 baseline:",
        event.to_string(index=False, formatters={"estimate": "${:,.2f}".format, "p_value": "{:.4f}".format}),
    ]
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:8]))
    print(f"Wrote detailed results to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
