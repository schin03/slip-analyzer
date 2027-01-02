from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.picks import parlays, top_picks
from app.data.daily import today_eastern
from app.db import Game, Player, Suggestion, Team, get_session

router = APIRouter(tags=["picks"])


@router.get("/picks/today")
def picks_today(session: Annotated[Session, Depends(get_session)]) -> dict:
    """Suggestions for today's games that have not started."""
    today = today_eastern()
    rows = session.execute(
        select(Suggestion, Player.name, Game)
        .join(Player, Player.id == Suggestion.player_id)
        .join(Game, Game.id == Suggestion.game_id)
        .where(Game.game_date == today, Game.starts_at > datetime.now(UTC))
    ).all()
    teams = dict(session.execute(select(Team.id, Team.abbreviation)).all())
    picks = top_picks(
        [
            {
                "game_id": s.game_id,
                "player_id": s.player_id,
                "player": name,
                "game": f"{teams[game.away_team_id]} @ {teams[game.home_team_id]}",
                "stat": s.stat,
                "side": s.side,
                "line": s.line,
                "projection": s.projection,
                "probability": s.probability,
                "min_odds": s.min_odds,
                "nearby": s.nearby,
            }
            for s, name, game in rows
        ]
    )
    return {
        "date": today,
        "generated_at": max((s.generated_at for s, _, _ in rows), default=None),
        "picks": picks,
        "parlays": parlays(picks),
    }
