"""Load hoopR schedule and player box score files (ADR-0006). Safe to re-run.

Usage: uv run python -m app.data.ingest [season ...]   (season = the year it ends)
"""

import io
import sys
import urllib.request
from datetime import datetime

import pyarrow.parquet as pq
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Game, Player, PlayerGameStats, Team, get_engine

RELEASES = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"
SCHEDULE_URL = RELEASES + "/espn_nba_schedules/nba_schedule_{season}.parquet"
BOX_URL = RELEASES + "/espn_nba_player_boxscores/player_box_{season}.parquet"
SEASONS = (2025, 2026, 2027)
NBA_TEAM_IDS = range(1, 31)  # everything else is all-star or exhibition

SCHEDULE_COLUMNS = [
    "game_id", "season", "season_type", "game_date", "date", "status_type_name",
    "home_id", "home_abbreviation", "home_display_name",
    "away_id", "away_abbreviation", "away_display_name",
]  # fmt: skip
BOX_COLUMNS = [
    "game_id", "game_date", "athlete_id", "athlete_display_name",
    "athlete_position_abbreviation", "team_id", "starter", "did_not_play",
    "minutes", "points", "rebounds", "assists", "three_point_field_goals_made",
]  # fmt: skip


def download(url: str, columns: list[str]) -> list[dict]:
    with urllib.request.urlopen(url, timeout=60) as response:
        return pq.read_table(io.BytesIO(response.read()), columns=columns).to_pylist()


def build_rows(schedule: list[dict], box: list[dict]) -> tuple[dict[type, list[dict]], int]:
    """Turn file rows into table rows, in foreign key order.

    Also returns how many NBA stat rows were skipped: no player id, or game not in the schedule.
    """
    teams, games, players, stats = {}, {}, {}, {}
    for row in schedule:
        if row["home_id"] not in NBA_TEAM_IDS or row["away_id"] not in NBA_TEAM_IDS:
            continue
        for side in ("home", "away"):
            teams[row[f"{side}_id"]] = {
                "id": row[f"{side}_id"],
                "abbreviation": row[f"{side}_abbreviation"],
                "name": row[f"{side}_display_name"],
            }
        games[row["game_id"]] = {
            "id": row["game_id"],
            "season": row["season"],
            "season_type": row["season_type"],
            "game_date": row["game_date"],
            "starts_at": datetime.fromisoformat(row["date"]),
            "home_team_id": row["home_id"],
            "away_team_id": row["away_id"],
            "status": row["status_type_name"],
        }

    skipped = 0
    # Oldest first, so each player keeps their most recent name and position.
    for row in sorted(box, key=lambda r: r["game_date"]):
        if row["team_id"] not in NBA_TEAM_IDS:
            continue
        if row["athlete_id"] is None or row["game_id"] not in games:
            skipped += 1
            continue
        players[row["athlete_id"]] = {
            "id": row["athlete_id"],
            "name": row["athlete_display_name"],
            "position": row["athlete_position_abbreviation"],
        }
        stats[row["game_id"], row["athlete_id"]] = {
            "game_id": row["game_id"],
            "player_id": row["athlete_id"],
            "team_id": row["team_id"],
            "starter": row["starter"],
            "did_not_play": row["did_not_play"],
            "minutes": row["minutes"],
            "points": row["points"],
            "rebounds": row["rebounds"],
            "assists": row["assists"],
            "threes": row["three_point_field_goals_made"],
        }

    tables = {Team: teams, Game: games, Player: players, PlayerGameStats: stats}
    return {model: list(rows.values()) for model, rows in tables.items()}, skipped


def upsert(session: Session, tables: dict[type, list[dict]]) -> None:
    for model, rows in tables.items():
        if not rows:
            continue
        statement = insert(model)
        keys = [column.name for column in model.__table__.primary_key]
        updates = {
            column.name: statement.excluded[column.name]
            for column in model.__table__.columns
            if column.name not in keys
        }
        session.execute(
            statement.on_conflict_do_update(index_elements=keys, set_=updates),
            rows,
            # Without this, rows with NULLs are split into many batches: slow on a hosted database.
            execution_options={"render_nulls": True},
        )


def main(seasons: list[int]) -> None:
    for season in sorted(seasons):
        tables, skipped = build_rows(
            download(SCHEDULE_URL.format(season=season), SCHEDULE_COLUMNS),
            download(BOX_URL.format(season=season), BOX_COLUMNS),
        )
        with Session(get_engine()) as session, session.begin():
            upsert(session, tables)
        counts = ", ".join(f"{len(rows)} {model.__tablename__}" for model, rows in tables.items())
        print(f"{season}: {counts}; {skipped} stat rows skipped")


if __name__ == "__main__":
    main([int(arg) for arg in sys.argv[1:]] or list(SEASONS))
