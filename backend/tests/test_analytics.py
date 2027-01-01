from dataclasses import dataclass
from datetime import date

import pytest

from app.analytics.backtest import build_cases
from app.analytics.model import Params, chances, min_odds, project

PARAMS = Params(5, 10, 100, 2.0, 0.0)


def test_chances_handles_half_lines_and_pushes():
    # Poisson with mean 2: P(0) = .1353, P(1) = .2707, P(2) = .2707
    over, push = chances(2.0, 2.0, 1.5)
    assert over == pytest.approx(0.5940, abs=1e-4) and push == 0
    over, push = chances(2.0, 2.0, 2)
    assert (over, push) == pytest.approx((0.3233, 0.2707), abs=1e-4)
    # More spread puts more weight on a high line.
    assert chances(20, 60, 34.5)[0] > chances(20, 20, 34.5)[0]
    assert chances(0, 0, 0.5) == (0.0, 0.0)


def test_min_odds():
    assert min_odds(0.54) == pytest.approx(2.0)
    assert min_odds(0.03) is None


def test_small_samples_are_pulled_to_the_prior():
    hot = [(30.0, 30.0)]  # one game at a point a minute
    assert 30 * 0.4 < project(hot, 0.4, PARAMS).mean < 30


@dataclass
class Row:
    game_date: date
    game_id: int
    points: int
    season: int = 2027
    player_id: int = 1
    position: str = "G"
    minutes: float = 30.0


def test_backtest_cases_never_see_the_predicted_date_or_later():
    rows = [Row(date(2027, 1, day), day, points=day) for day in range(1, 21)]

    cases = build_cases(rows, ("points",))

    first = cases[0]
    assert first.actual == 16 and [s for _, s in first.past] == list(range(1, 16))
    assert first.prior_rate == pytest.approx(sum(range(1, 16)) / (15 * 30))
    # Changing the future leaves an earlier case as it was.
    changed = build_cases(rows[:16] + [replace_points(r) for r in rows[16:]], ("points",))
    assert changed[0].past == first.past and changed[0].prior_rate == first.prior_rate


def replace_points(row: Row) -> Row:
    return Row(row.game_date, row.game_id, points=99)
