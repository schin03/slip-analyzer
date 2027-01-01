from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.picks import candidates, parlays, rate, top_picks
from app.config import get_settings
from app.data import daily
from app.db import Game, Player, Suggestion, Team, get_engine


def pick(player_id, game_id, probability, min_odds=2.0):
    return {
        "player_id": player_id,
        "game_id": game_id,
        "probability": probability,
        "min_odds": min_odds,
    }


def test_rate_takes_the_likelier_side_and_limits_the_odds():
    under = rate(10.0, 10.0, 10.5)
    assert under["side"] == "under" and under["min_odds"] == 1 / (under["probability"] - 0.04)
    assert [n["line"] for n in under["nearby"]] == [9.5, 11.5]
    assert rate(30.0, 30.0, 10.5) is None  # too likely: minimum odds under 1.6


def test_one_pick_per_player_and_parlays_cross_games():
    picks = top_picks([pick(1, 10, 0.6), pick(1, 10, 0.65), pick(2, 10, 0.62), pick(3, 11, 0.5)])
    assert [p["probability"] for p in picks] == [0.65, 0.62, 0.5]
    (only,) = parlays(picks)
    assert [leg["player_id"] for leg in only["legs"]] == [1, 3]
    assert only["probability"] == pytest.approx(0.325) and only["min_odds"] == 4.0


@dataclass
class Row:
    game_date: date
    game_id: int
    player_id: int
    team_id: int = 1
    position: str = "G"
    minutes: float = 30.0
    points: int = 10
    rebounds: int = 5
    assists: int = 5
    threes: int = 2


def test_candidates_skip_absent_players_and_ignore_today():
    start = date(2027, 1, 1)
    # Values vary so that the likelier side is not a near certainty.
    rows = [
        Row(start + timedelta(day), day, player, points=6 + day % 9)
        for day in range(20)
        for player in (1, 2)
        if player == 1 or day < 17  # player 2 missed the last three
    ]
    today = start + timedelta(20)

    found = candidates(rows, {1: 99}, today)

    assert found and {p["player_id"] for p in found} == {1}
    assert {p["game_id"] for p in found} == {99}
    assert candidates(rows + [Row(today, 99, 1, points=60)], {1: 99}, today) == found


@pytest.mark.skipif(get_settings().database_url is None, reason="DATABASE_URL is not set")
def test_running_the_job_twice_does_not_duplicate(monkeypatch):
    today, now = date(2099, 1, 1), datetime(2099, 1, 1, tzinfo=UTC)
    with Session(get_engine()) as session:  # never committed
        session.add_all([Team(id=i, abbreviation="T", name="T") for i in (901, 902)])
        session.add(Player(id=900001, name="Test", position="G"))
        session.flush()
        session.add(
            Game(
                id=900001, season=2099, season_type=2, game_date=today,
                starts_at=now + timedelta(hours=1), home_team_id=901, away_team_id=902,
                status="STATUS_SCHEDULED",
            )
        )  # fmt: skip
        session.flush()
        found = {"game_id": 900001, "player_id": 900001, "stat": "points"} | rate(10.0, 10.0, 10.5)
        monkeypatch.setattr(daily, "load", lambda session: [])
        monkeypatch.setattr(daily, "candidates", lambda *args: [found])

        daily.suggest(session, today, now)
        daily.suggest(session, today, now)

        count = select(func.count()).select_from(Suggestion).where(Suggestion.game_id == 900001)
        assert session.scalar(count) == 1
