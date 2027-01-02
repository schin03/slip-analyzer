"""The daily job: update stats, then save today's suggestions. Safe to re-run.

Usage: uv run python -m app.data.daily
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.analytics.backtest import load
from app.analytics.picks import candidates
from app.data import ingest
from app.db import Game, Suggestion, get_engine


def today_eastern() -> date:
    """Game dates are US Eastern."""
    return datetime.now(ZoneInfo("America/New_York")).date()


def suggest(session: Session, today: date, now: datetime) -> int:
    """Replace the suggestions for today's games that have not started."""
    upcoming = session.scalars(
        select(Game).where(
            Game.game_date == today, Game.status == "STATUS_SCHEDULED", Game.starts_at > now
        )
    ).all()
    if not upcoming:
        return 0
    games = {team: g.id for g in upcoming for team in (g.home_team_id, g.away_team_id)}
    picks = candidates(load(session), games, today)
    session.execute(delete(Suggestion).where(Suggestion.game_id.in_(set(games.values()))))
    if picks:
        session.execute(insert(Suggestion), [pick | {"generated_at": now} for pick in picks])
    return len(picks)


def main() -> None:
    ingest.main(list(ingest.SEASONS))
    today = today_eastern()
    with Session(get_engine()) as session, session.begin():
        count = suggest(session, today, datetime.now(UTC))
    print(f"{today}: {count} suggestions saved")


if __name__ == "__main__":
    main()
