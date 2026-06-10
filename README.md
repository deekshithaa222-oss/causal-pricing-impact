# causal-pricing-impact

![Python](https://img.shields.io/badge/Python-3.10-blue)
![Causal Inference](https://img.shields.io/badge/Causal%20Inference-DiD%20%7C%20Synthetic%20Control-green)
![Pricing](https://img.shields.io/badge/Pricing-Strategy-orange)
![Stats](https://img.shields.io/badge/Stats-linearmodels-lightgrey)

Measure the revenue impact of a B2B-style pricing policy change using causal inference. The project simulates a reserve-pricing policy rollout for three advertiser segments in week 10 of a 20-week panel, then compares naive before/after analysis, Difference-in-Differences, and Synthetic Control.

## Business Problem

A pricing team changes reserve pricing for a subset of advertiser segments. Revenue rises after the rollout, but the market is also growing, seasonality is changing, and a competitor runs a promotion during weeks 13-15. The core question is:

> How much revenue lift came from the pricing policy itself?

Simple before/after analysis is not enough because it confounds the pricing effect with external market movement. This project uses control segments to estimate the counterfactual revenue path.

## Project Structure

```text
data/simulate_data.py
  -> data/panel_data.csv

analysis/did_analysis.py
  -> analysis/did_results.txt

analysis/synthetic_control.py
  -> analysis/synthetic_control_plot.png
  -> analysis/synth_weights.csv
  -> analysis/placebo_tests.csv

analysis/naive_comparison.py
  -> analysis/naive_vs_did.png

notebooks/full_analysis.ipynb
  -> end-to-end business walkthrough
```

## Quickstart

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the full analysis:

```bash
python data/simulate_data.py
python analysis/did_analysis.py
python analysis/synthetic_control.py
python analysis/naive_comparison.py
```

The required end-to-end path is:

```bash
python data/simulate_data.py && python analysis/did_analysis.py && python analysis/synthetic_control.py
```

Note: this project targets Python 3.10. The pinned scientific stack may try to build from source on newer unsupported Python versions.

## Methods

| Method | What it estimates | Why it matters |
| --- | --- | --- |
| Naive before/after | Post-policy treated revenue minus pre-policy treated revenue | Useful as a baseline, but biased by trend, seasonality, and shocks. |
| Difference-in-Differences | Change in treated segments minus change in controls | Controls for common time shocks and stable segment differences. |
| Synthetic Control | Treated revenue compared to weighted control-segment counterfactual | Builds a closer pre-policy match when simple average controls are too rough. |

## Results Summary

Run the scripts to refresh exact values. With the default seed, the expected pattern is:

| Method | Estimate | Lift | CI | p-value |
| --- | ---: | --- | --- | --- |
| Naive before/after | Higher than causal estimate | Overstates lift | n/a | n/a |
| DiD panel fixed effects | Positive revenue lift per segment-week | Causal estimate | Printed in `analysis/did_results.txt` | Printed in `analysis/did_results.txt` |
| Synthetic Control | Positive post-policy gap | Counterfactual estimate | Placebo RMSPE ratio | Placebo p-value |

**Key finding:** the pricing policy creates real revenue lift, but the naive before/after estimate is misleading because it mixes true pricing impact with market growth, seasonality, and a competitor promotion shock.

## Assumptions

Difference-in-Differences assumes treated and control segments would have followed parallel trends without the policy. The event-study output helps check whether treated segments were already diverging before week 10.

Synthetic Control assumes a weighted combination of untreated segments can approximate the treated group before the intervention. The pre-policy fit and placebo tests provide a practical diagnostic for that assumption.

## What This Applies To In Real Pricing Decisions

This workflow applies when a pricing team rolls out a policy to some segments before others, such as reserve-price changes, discount eligibility rules, floor-price tuning, packaging changes, or sales-led price increases. It helps answer whether revenue changed because of the pricing decision rather than because of demand shifts, competitor actions, or normal seasonality.

For production use, replace the synthetic data with segment-week revenue, impressions, product mix, sales activity, competitor signals, and margin data. The same approach can be extended to estimate impact on gross margin, RPM, conversion, churn, or advertiser retention.
