"""Walk-forward backtest: every prediction uses only games from earlier dates.

Usage: uv run python -m app.analytics.backtest [--tune] [stat ...]

Settings are tuned on TUNE_SEASON and reported on TEST_SEASON, which tuning never sees.
"""

import itertools
import math
import statistics
import sys
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.model import (
    MIN_GAMES,
    MIN_MINUTES,
    SINGLE_ODDS,
    Params,
    chances,
    min_odds,
    project,
    variance,
)
from app.analytics.stats import PARAMS, STATS
from app.db import Game, Player, PlayerGameStats, get_engine

TUNE_SEASON, TEST_SEASON = 2026, 2027
BOOK_ODDS = 1.87  # a typical two-sided prop price
PICKS_PER_DAY = 5


@dataclass(frozen=True)
class Case:
    """One player-game to predict, with only what was known beforehand."""

    season: int
    date: object
    game_id: int
    history: list[tuple[float, float]]  # shared and growing: use history[:seen]
    seen: int
    season_from: int  # index in history where this season starts
    prior_rate: float
    actual: float

    @property
    def past(self) -> list[tuple[float, float]]:
        return self.history[max(0, self.seen - 100) : self.seen]


def load(session: Session) -> list:
    query = (
        select(
            Game.season,
            Game.game_date,
            Game.id.label("game_id"),
            PlayerGameStats.player_id,
            Player.position,
            PlayerGameStats.minutes,
            PlayerGameStats.points,
            PlayerGameStats.rebounds,
            PlayerGameStats.assists,
            PlayerGameStats.threes,
        )
        .join(Game, Game.id == PlayerGameStats.game_id)
        .join(Player, Player.id == PlayerGameStats.player_id)
        .where(PlayerGameStats.did_not_play.is_(False), PlayerGameStats.minutes > 0)
        .order_by(Game.game_date, Game.id)
    )
    return session.execute(query).all()


def build_cases(rows: Iterable, columns: tuple[str, ...]) -> list[Case]:
    """Rows must be in date order. A whole date is predicted before any of it is learned."""
    history: dict[int, list] = defaultdict(list)
    season_from: dict[tuple[int, int], int] = {}
    position_totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    cases = []
    for _, day in itertools.groupby(rows, key=lambda r: r.game_date):
        played = []
        for row in day:
            values = [getattr(row, column) for column in columns]
            if None in values:
                continue
            played.append((row, float(sum(values))))
        for row, actual in played:
            past = history[row.player_id]
            stat, minutes = position_totals[row.position]
            if len(past) < MIN_GAMES or not minutes:
                continue
            start = season_from.get((row.player_id, row.season), len(past))
            cases.append(
                Case(
                    season=row.season,
                    date=row.game_date,
                    game_id=row.game_id,
                    history=past,
                    seen=len(past),
                    season_from=start,
                    prior_rate=stat / minutes,
                    actual=actual,
                )
            )
        for row, actual in played:
            season_from.setdefault((row.player_id, row.season), len(history[row.player_id]))
            history[row.player_id].append((row.minutes, actual))
            position_totals[row.position][0] += actual
            position_totals[row.position][1] += row.minutes
    return cases


def season_average(case: Case) -> float:
    """The baseline: this season's average, or recent games if the season has not started."""
    start = case.season_from if case.season_from < case.seen else max(0, case.seen - 82)
    return statistics.fmean(stat for _, stat in case.history[start : case.seen])


def eligible(cases: list[Case], season: int, params: Params) -> list[tuple[Case, float]]:
    """(case, projected mean) for players projected to play enough minutes."""
    out = []
    for case in cases:
        if case.season != season:
            continue
        projection = project(case.past, case.prior_rate, params)
        if projection.minutes >= MIN_MINUTES:
            out.append((case, projection.mean))
    return out


def fit_variance(pairs: list[tuple[float, float]]) -> tuple[float, float]:
    """Least squares of squared error on mean and mean^2, over (mean, actual) pairs."""
    s11 = sum(m * m for m, _ in pairs)
    s12 = sum(m**3 for m, _ in pairs)
    s22 = sum(m**4 for m, _ in pairs)
    t1 = sum(m * (a - m) ** 2 for m, a in pairs)
    t2 = sum(m * m * (a - m) ** 2 for m, a in pairs)
    det = s11 * s22 - s12 * s12
    linear, square = (t1 * s22 - t2 * s12) / det, (t2 * s11 - t1 * s12) / det
    if square < 0:
        return t1 / s11, 0.0
    if linear < 0:
        return 0.0, t2 / s22
    return linear, square


def tune(cases: list[Case]) -> Params:
    # The same players for every setting, so the errors are comparable.
    base = Params(10, 30, 200, 1, 0)
    pool = [case for case, _ in eligible(cases, TUNE_SEASON, base)]

    def error(params: Params) -> float:
        return sum((project(c.past, c.prior_rate, params).mean - c.actual) ** 2 for c in pool)

    grid = itertools.product((2, 3, 5, 8), (5, 8, 15, 25, 40), (0, 25, 50, 150))
    best = min((replace(base, minutes_half_life=a, rate_half_life=b, prior_minutes=c)
                for a, b, c in grid), key=error)  # fmt: skip
    pairs = [(mean, case.actual) for case, mean in eligible(cases, TUNE_SEASON, best)]
    linear, square = fit_variance(pairs)
    return replace(best, var_linear=round(linear, 4), var_square=round(square, 5))


def half_line(value: float) -> float:
    return math.floor(value) + 0.5


def stand_in_lines(case: Case) -> set[float]:
    """No historical lines exist, so set them around the last 10 games, not around the model."""
    recent = statistics.fmean(stat for _, stat in case.history[case.seen - 10 : case.seen])
    return {half_line(recent * scale) for scale in (0.7, 1.0, 1.3)}


def score(predictions: list[tuple[float, bool]]) -> tuple[float, float]:
    """Brier score and log loss. Lower is better."""
    brier = statistics.fmean((p - hit) ** 2 for p, hit in predictions)
    loss = -statistics.fmean(
        math.log(min(max(p if hit else 1 - p, 1e-6), 1.0)) for p, hit in predictions
    )
    return brier, loss


def calibration(predictions: list[tuple[float, bool]]) -> None:
    bins = defaultdict(list)
    for p, hit in predictions:
        bins[min(int(p * 10), 9)].append((p, hit))
    print("    predicted  actual      n")
    for _, group in sorted(bins.items()):
        predicted = statistics.fmean(p for p, _ in group)
        actual = statistics.fmean(hit for _, hit in group)
        print(f"    {predicted:8.1%}  {actual:6.1%}  {len(group):6}")


def selected_picks(rows: list[tuple[Case, float]], params: Params) -> None:
    """Copy the product: each day take the biggest gaps against a stand-in book.

    The stand-in posts the median of the last 10 games at the same price on both sides.
    """
    every, days = [], defaultdict(list)
    for case, mean in rows:
        recent = [stat for _, stat in case.history[case.seen - 10 : case.seen]]
        line = half_line(statistics.median(recent))
        over = chances(mean, variance(mean, params), line)[0]
        p, hit = max((over, case.actual > line), (1 - over, case.actual < line))
        every.append((p, hit))
        # The product only offers singles whose minimum odds fall in SINGLE_ODDS.
        lowest = min_odds(p)
        if lowest is not None and SINGLE_ODDS[0] <= lowest <= min(SINGLE_ODDS[1], BOOK_ODDS):
            days[case.date].append((p, hit, case.game_id))

    picks, parlays = [], []
    for candidates in days.values():
        top = sorted(candidates, reverse=True)[:PICKS_PER_DAY]
        picks += [(p, hit) for p, hit, _ in top]
        other = next((c for c in top[1:] if c[2] != top[0][2]), None)
        if other:
            parlays.append((top[0][0] * other[0], top[0][1] and other[1]))

    print(f"  selection rule vs stand-in book at {BOOK_ODDS} (break-even {1 / BOOK_ODDS:.1%})")
    groups = (("all lines", every), ("top picks", picks), ("2-leg parlay", parlays))
    for name, group in groups:
        if not group:
            continue
        predicted = statistics.fmean(p for p, _ in group)
        actual = statistics.fmean(hit for _, hit in group)
        print(f"    {name:12}  predicted {predicted:.1%}  actual {actual:.1%}  n {len(group)}")


def report(cases: list[Case], params: Params) -> None:
    rows = eligible(cases, TEST_SEASON, params)
    tuning = eligible(cases, TUNE_SEASON, params)
    # The baseline gets its own variance fit, so only the mean differs.
    linear, square = fit_variance([(season_average(c), c.actual) for c, _ in tuning])
    baseline = replace(params, var_linear=linear, var_square=square)

    for name, mean_of, spread in (
        ("model", lambda case, mean: mean, params),
        ("season average", lambda case, mean: season_average(case), baseline),
    ):
        predictions, errors = [], []
        for case, model_mean in rows:
            mean = mean_of(case, model_mean)
            errors.append(mean - case.actual)
            for line in stand_in_lines(case):
                p = chances(mean, variance(mean, spread), line)[0]
                predictions.append((p, case.actual > line))
        brier, loss = score(predictions)
        print(
            f"  {name:15} MAE {statistics.fmean(map(abs, errors)):.3f}  "
            f"bias {statistics.fmean(errors):+.3f}  Brier {brier:.4f}  log loss {loss:.4f}"
        )
        if name == "model":
            model_predictions = predictions
    print(f"  model calibration, season {TEST_SEASON}, {len(rows)} player-games")
    calibration(model_predictions)
    selected_picks(rows, params)


def main(args: list[str]) -> None:
    tuning = "--tune" in args
    names = [a for a in args if a != "--tune"] or list(STATS)
    with Session(get_engine()) as session:
        rows = load(session)
    for name in names:
        print(f"\n== {name} ==")
        cases = build_cases(rows, STATS[name])
        params = tune(cases) if tuning else PARAMS[name]
        print(f"  {params}")
        report(cases, params)


if __name__ == "__main__":
    main(sys.argv[1:])
