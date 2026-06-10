"""Manual synthetic control analysis with placebo tests."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize


DATA_PATH = Path("data/panel_data.csv")
PLOT_PATH = Path("analysis/synthetic_control_plot.png")
WEIGHTS_PATH = Path("analysis/synth_weights.csv")
PLACEBO_PATH = Path("analysis/placebo_tests.csv")


def fit_weights(target_pre: np.ndarray, donor_pre: np.ndarray) -> np.ndarray:
    n_controls = donor_pre.shape[1]

    def objective(weights: np.ndarray) -> float:
        synthetic = donor_pre @ weights
        return float(np.mean((target_pre - synthetic) ** 2))

    constraints = {"type": "eq", "fun": lambda weights: np.sum(weights) - 1}
    bounds = [(0, 1)] * n_controls
    start = np.repeat(1 / n_controls, n_controls)
    result = minimize(objective, start, method="SLSQP", bounds=bounds, constraints=constraints)
    if not result.success:
        raise RuntimeError(f"Synthetic control optimization failed: {result.message}")
    return result.x


def build_series(df: pd.DataFrame, treated_segments: list[str]) -> tuple[pd.Series, pd.DataFrame]:
    treated = df[df["segment"].isin(treated_segments)].groupby("week")["revenue"].mean()
    controls = df[~df["segment"].isin(treated_segments)].pivot(index="week", columns="segment", values="revenue")
    return treated, controls


def rmspe(actual: pd.Series, synthetic: pd.Series, weeks: list[int]) -> float:
    return float(np.sqrt(np.mean((actual.loc[weeks] - synthetic.loc[weeks]) ** 2)))


def placebo_tests(df: pd.DataFrame) -> pd.DataFrame:
    control_segments = sorted(df.loc[df["treated"] == 0, "segment"].unique())
    rows = []
    pre_weeks = list(range(1, 10))
    post_weeks = list(range(10, 21))
    for fake in control_segments:
        actual = df[df["segment"] == fake].set_index("week")["revenue"]
        donor = df[(df["treated"] == 0) & (df["segment"] != fake)].pivot(index="week", columns="segment", values="revenue")
        weights = fit_weights(actual.loc[pre_weeks].to_numpy(), donor.loc[pre_weeks].to_numpy())
        synthetic = pd.Series(donor.to_numpy() @ weights, index=donor.index)
        rows.append(
            {
                "fake_treated_segment": fake,
                "pre_rmspe": rmspe(actual, synthetic, pre_weeks),
                "post_rmspe": rmspe(actual, synthetic, post_weeks),
                "rmspe_ratio": rmspe(actual, synthetic, post_weeks) / rmspe(actual, synthetic, pre_weeks),
                "post_gap": float((actual.loc[post_weeks] - synthetic.loc[post_weeks]).mean()),
            }
        )
    return pd.DataFrame(rows).sort_values("rmspe_ratio", ascending=False)


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    treated_segments = sorted(df.loc[df["treated"] == 1, "segment"].unique())
    treated, controls = build_series(df, treated_segments)
    pre_weeks = list(range(1, 10))
    post_weeks = list(range(10, 21))

    weights = fit_weights(treated.loc[pre_weeks].to_numpy(), controls.loc[pre_weeks].to_numpy())
    synthetic = pd.Series(controls.to_numpy() @ weights, index=controls.index, name="synthetic_control")
    avg_lift = float((treated.loc[post_weeks] - synthetic.loc[post_weeks]).mean())

    weights_df = pd.DataFrame({"control_segment": controls.columns, "weight": weights}).sort_values("weight", ascending=False)
    placebo_df = placebo_tests(df)
    actual_ratio = rmspe(treated, synthetic, post_weeks) / rmspe(treated, synthetic, pre_weeks)
    placebo_p = float((placebo_df["rmspe_ratio"] >= actual_ratio).mean())

    WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    weights_df.to_csv(WEIGHTS_PATH, index=False)
    placebo_df.to_csv(PLACEBO_PATH, index=False)

    plt.figure(figsize=(10, 6))
    plt.plot(treated.index, treated.values, label="Treated segments", linewidth=2.5)
    plt.plot(synthetic.index, synthetic.values, label="Synthetic control", linewidth=2.5, linestyle="--")
    plt.axvline(10, color="black", linestyle=":", label="Pricing policy starts")
    plt.axvspan(13, 15, color="orange", alpha=0.12, label="Competitor promo shock")
    plt.title("Synthetic Control: Revenue Counterfactual")
    plt.xlabel("Week")
    plt.ylabel("Average weekly revenue")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_PATH, dpi=160)

    print(f"Synthetic control average post-policy lift: ${avg_lift:,.2f} per segment-week")
    print(f"Placebo RMSPE-ratio p-value: {placebo_p:.3f}")
    print(f"Wrote plot to {PLOT_PATH}")
    print(f"Wrote weights to {WEIGHTS_PATH} and placebo tests to {PLACEBO_PATH}")


if __name__ == "__main__":
    main()
