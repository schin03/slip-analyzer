# Backtest of the projection model

Run on 2027-01-01. Reproduce with `uv run python -m app.analytics.backtest` from `backend/`.

## Method
- **Projection:** recency-weighted minutes x recency-weighted per-minute rate. The rate is pulled
  towards the position average when a player has few minutes.
- **Probability:** negative binomial (Poisson when the spread is small) around that mean, with the
  spread fitted to past errors. PRA uses each game's total.
- **No leakage:** a whole date is predicted before any of its results are learned.
- **Tuning:** settings chosen on 2025-26 only. Results below are 2026-27 (to 2026-12-30), which
  tuning did not see. History starts in 2024-25.
- **Who is rated:** players with 15+ earlier games and 20+ projected minutes, who then played.
- **Baseline:** the season average, given the same kind of distribution with its own fitted spread.

## Stand-in lines
There are no historical Bet365 lines. Calibration uses half-point lines at 0.7x, 1.0x and 1.3x the
player's last-10 average, so they do not depend on the model being tested.

## Model against the season average (lower is better)
| Stat | Brier | Baseline | Log loss | Baseline | Average miss | Baseline |
|---|---|---|---|---|---|---|
| Points | 0.2091 | 0.2134 | 0.606 | 0.626 | 5.22 | 5.23 |
| Rebounds | 0.2076 | 0.2145 | 0.603 | 0.627 | 2.00 | 2.03 |
| Assists | 0.2123 | 0.2193 | 0.613 | 0.660 | 1.54 | 1.57 |
| Threes | 0.2108 | 0.2197 | 0.608 | 0.714 | 1.03 | 1.04 |
| PRA | 0.1913 | 0.1950 | 0.565 | 0.580 | 6.60 | 6.59 |

The model is better on probabilities for every stat, but only slightly. Its average miss is about
the same as the season average's.

## Calibration
Between 10% and 85%, predictions are mostly within 3 points of what happened. Where they differ,
the model tends to be a little too high on overs. The worst bucket is PRA around 66% (actual 59%).
It over-projects points by 0.4 and PRA by 0.5 in 2026-27.

## Selection rule
Each day: take the 5 biggest gaps against a stand-in book that posts the last-10 median at 1.87
both ways, keeping only picks whose minimum odds fall between 1.6 and 1.87.

| Stat | Predicted | Actual | Picks |
|---|---|---|---|
| Points | 65.1% | 67.0% | 345 |
| Rebounds | 65.4% | 69.3% | 342 |
| Assists | 65.3% | 69.4% | 340 |
| Threes | 65.4% | 69.0% | 345 |
| PRA | 65.0% | 64.2% | 344 |

Two-leg parlays of the top picks predicted about 43% and hit 43-49% (68 per stat, too few to
separate from chance).

## Tried and left out
- **Home/away and back-to-backs:** no measurable change on the tuning season.
- **Opponent defense** (capped at 10%): slightly lower error on the tuning season, no gain on
  2026-27.

## What this cannot show
- **Profit against Bet365.** The stand-in book is naive. A real book knows about injuries and
  lineups, so the biggest gaps against it will more often be the model's mistakes. Expect picks to
  hit less often than above.
- **Injury news and late scratches.** Only players who played are rated, and the model does not
  know who else is out.
- **Season change.** One partial season of held-out data, about 6,500 player-games per stat,
  and picks on the same night are not independent.

Only grading real suggestions against real Bet365 prices can show whether there is an edge.
