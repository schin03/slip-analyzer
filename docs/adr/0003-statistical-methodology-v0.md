# ADR-0003: Statistical methodology v0.1 (draft)

- **Status:** Proposed (to be refined with data)
- **Date:** 2026-11-07, revised 2026-12-31

## Summary
Revised 2026-12-31 for typed Bet365 lines. Thresholds and adjustments are drafts until backtested.

1. Odds are stored as decimal; the UI can display decimal or American.
2. **Predict the stat, not the bet.** Project minutes and per-minute production from recent and season games, shrinking small samples toward the longer-term average. Turn the projection into a probability distribution, so any line can be rated.
3. Start with points, then rebounds, assists, threes and PRA. PRA is modelled from per-game totals, because the three stats are not independent.
4. Games the player did not play are missing values, never zeros.
5. Lines: "X+" is treated as over X - 0.5. Whole-number over/under lines can push, and expected value must allow for it.
6. Adjustments must be capped, explainable and shown to help in the backtest. Recency weighting covers the minutes trend. Home/away, back-to-backs and opponent defense were tried and left out ([backtest](../backtest.md)). The manual "questionable or out" flag remains.
7. Lowest odds worth taking = 1 / (estimated probability - 0.04). Implied probability = 1 / decimal odds. **Edge = estimated probability - implied probability**, which works for one-sided "X+" lines. It includes the bookmaker margin, so it is conservative. Where both sides are entered, the margin-free probability can also be shown.
8. Draft filter: edge >= 4 points, odds >= 1.40, >= 15 games, >= 20 mpg, not flagged. The UI says why a pick was hidden.
9. Parlays: legs from different games multiply (probability and odds). Legs from the same game are rejected for now because they are correlated.
10. Every rated line is saved with line, odds, model version, rationale and time before the game, then graded after it.
11. Backtests use only games before the predicted date, and report calibration (do 70% picks hit about 70%?).
12. Game lines need a separate team model, built after player props.

## Honest expectation
Sportsbook lines are efficient. A simple rules model will probably not beat them consistently. The product is framed as transparent statistical analysis, not a promise of profit.

## Later
"High Upside" table (5-7 picks) and "Play of the Day" definitions to be proposed and approved in a later sprint. A machine-learning model is kept only if it beats this baseline on the same backtest.
