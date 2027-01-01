from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.data.ingest import build_rows, upsert
from app.db import Game, PlayerGameStats, get_engine

# Negative ids cannot collide with real rows in a development database.
GAME = {
    "game_id": -1, "season": 2027, "season_type": 2, "game_date": date(2027, 1, 1),
    "date": "2027-01-02T00:30Z", "status_type_name": "STATUS_FINAL",
    "home_id": 1, "home_abbreviation": "ATL", "home_display_name": "Atlanta Hawks",
    "away_id": 2, "away_abbreviation": "BOS", "away_display_name": "Boston Celtics",
}  # fmt: skip
PLAYED = {
    "game_id": -1, "game_date": date(2027, 1, 1), "athlete_id": -1,
    "athlete_display_name": "Test Player", "athlete_position_abbreviation": "G",
    "team_id": 1, "starter": True, "did_not_play": False, "minutes": 30.0,
    "points": 20, "rebounds": 5, "assists": 4, "three_point_field_goals_made": 2,
}  # fmt: skip
SAT = PLAYED | {
    "athlete_id": -2, "starter": False, "did_not_play": True, "minutes": None,
    "points": None, "rebounds": None, "assists": None, "three_point_field_goals_made": None,
}  # fmt: skip


def test_build_rows_drops_non_nba_games_and_counts_skipped_stats():
    all_star = GAME | {"game_id": -2, "home_id": 130579}
    orphan = PLAYED | {"game_id": -3}

    anonymous = PLAYED | {"athlete_id": None}

    tables, skipped = build_rows([GAME, all_star], [PLAYED, orphan, anonymous])

    assert [g["id"] for g in tables[Game]] == [-1]
    assert len(tables[PlayerGameStats]) == 1
    assert skipped == 2


@pytest.mark.skipif(get_settings().database_url is None, reason="DATABASE_URL is not set")
def test_upsert_twice_updates_without_duplicating():
    with get_engine().connect() as connection:
        transaction = connection.begin()
        with Session(connection) as session:
            upsert(session, build_rows([GAME], [PLAYED, SAT])[0])
            upsert(session, build_rows([GAME], [PLAYED | {"points": 22}, SAT])[0])

            ours = PlayerGameStats.game_id == -1
            assert session.scalar(select(func.count()).where(ours)) == 2
            assert session.get(PlayerGameStats, (-1, -1)).points == 22
            assert session.get(PlayerGameStats, (-1, -2)).points is None
        transaction.rollback()
