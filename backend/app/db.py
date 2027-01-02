"""Database engine and session handling."""

from collections.abc import Iterator
from datetime import date, datetime
from functools import lru_cache

from sqlalchemy import JSON, DateTime, Engine, ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import get_settings


class Base(DeclarativeBase):
    """Parent class for all table models."""


# Primary keys are hoopR/ESPN ids, so re-ingesting updates rows instead of duplicating them.


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    abbreviation: Mapped[str]
    name: Mapped[str]


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    season: Mapped[int]  # the year the season ends
    season_type: Mapped[int]  # 2 regular, 3 playoffs, 5 play-in
    game_date: Mapped[date] = mapped_column(index=True)  # US Eastern
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    status: Mapped[str]  # e.g. STATUS_SCHEDULED, STATUS_FINAL, STATUS_POSTPONED


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str]
    position: Mapped[str]


class PlayerGameStats(Base):
    """One player in one game. Missing values stay NULL, never zero (ADR-0003)."""

    __tablename__ = "player_game_stats"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), primary_key=True, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))  # on the stat row: trades
    starter: Mapped[bool]
    did_not_play: Mapped[bool]
    minutes: Mapped[float | None]
    points: Mapped[int | None]
    rebounds: Mapped[int | None]
    assists: Mapped[int | None]
    threes: Mapped[int | None]


class Suggestion(Base):
    """One suggested single. Rows of started games are kept, for grading later."""

    __tablename__ = "suggestions"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), primary_key=True)
    stat: Mapped[str] = mapped_column(primary_key=True)
    side: Mapped[str]  # over or under
    line: Mapped[float]
    projection: Mapped[float]
    probability: Mapped[float]
    min_odds: Mapped[float]
    nearby: Mapped[list[dict]] = mapped_column(JSON)  # [{line, min_odds}] for the same side
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    if settings.database_url is None:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy backend/.env.example to backend/.env and fill it in."
        )
    return create_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed afterwards."""
    with Session(get_engine()) as session:
        yield session
