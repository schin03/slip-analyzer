"""Turn projections into suggested singles and 2-leg parlays. Pure functions."""

import itertools
from collections import defaultdict
from collections.abc import Sequence
from datetime import date

from app.analytics.model import (
    MAX_HISTORY,
    MIN_GAMES,
    MIN_MINUTES,
    SINGLE_ODDS,
    chances,
    median_line,
    min_odds,
    project,
    variance,
)
from app.analytics.stats import PARAMS, STATS

RECENT_TEAM_GAMES = 3  # a player absent from all of these is probably out
TOP_PICKS = 10
TOP_PARLAYS = 3


def candidates(rows: Sequence, games: dict[int, int], today: date) -> list[dict]:
    """Every pick worth suggesting today.

    rows are played games as returned by backtest.load, in date order.
    games maps each team playing today to its game id.
    """
    past = [row for row in rows if row.game_date < today]
    by_player, team_games = defaultdict(list), defaultdict(dict)
    for row in past:
        by_player[row.player_id].append(row)
        team_games[row.team_id][row.game_id] = None  # a dict keeps date order

    out = []
    for stat, columns in STATS.items():
        params = PARAMS[stat]
        totals = defaultdict(lambda: [0.0, 0.0])  # position -> stat, minutes
        histories = defaultdict(list)
        for row in past:
            values = [getattr(row, column) for column in columns]
            if None in values:
                continue
            total = float(sum(values))
            histories[row.player_id].append((row.minutes, total))
            totals[row.position][0] += total
            totals[row.position][1] += row.minutes

        for player_id, history in histories.items():
            last = by_player[player_id][-1]
            if last.team_id not in games or len(history) < MIN_GAMES:
                continue
            recent = list(team_games[last.team_id])[-RECENT_TEAM_GAMES:]
            if last.game_id not in recent:
                continue
            scored, minutes = totals[last.position]
            projection = project(history[-MAX_HISTORY:], scored / minutes, params)
            if projection.minutes < MIN_MINUTES:
                continue
            pick = rate(projection.mean, variance(projection.mean, params), median_line(history))
            if pick:
                ids = {"game_id": games[last.team_id], "player_id": player_id, "stat": stat}
                out.append(ids | pick)
    return out


def rate(mean: float, var: float, line: float) -> dict | None:
    """The likelier side of a half-point line, if its minimum odds are in SINGLE_ODDS."""
    over = chances(mean, var, line)[0]
    side, probability = ("over", over) if over >= 0.5 else ("under", 1 - over)
    lowest = min_odds(probability)
    if lowest is None or not SINGLE_ODDS[0] <= lowest <= SINGLE_ODDS[1]:
        return None
    nearby = []
    for other in (line - 1, line + 1):
        if other < 0:
            continue
        p = chances(mean, var, other)[0]
        price = min_odds(p if side == "over" else 1 - p)
        if price is not None:
            nearby.append({"line": other, "min_odds": round(price, 2)})
    return {
        "side": side,
        "line": line,
        "projection": mean,
        "probability": probability,
        "min_odds": lowest,
        "nearby": nearby,
    }


def top_picks(picks: list[dict]) -> list[dict]:
    """Most likely first, one per player: a player's stats move together."""
    best = {}
    for pick in sorted(picks, key=lambda p: p["probability"], reverse=True):
        best.setdefault(pick["player_id"], pick)
    return list(best.values())[:TOP_PICKS]


def parlays(picks: list[dict]) -> list[dict]:
    """Best 2-leg pairs from different games. No leg is used twice."""
    pairs = sorted(
        (
            pair
            for pair in itertools.combinations(picks, 2)
            if pair[0]["game_id"] != pair[1]["game_id"]
        ),
        key=lambda pair: pair[0]["probability"] * pair[1]["probability"],
        reverse=True,
    )
    used, out = set(), []
    for a, b in pairs:
        if len(out) == TOP_PARLAYS:
            break
        if a["player_id"] in used or b["player_id"] in used:
            continue
        used |= {a["player_id"], b["player_id"]}
        out.append(
            {
                "legs": [a, b],
                "probability": a["probability"] * b["probability"],
                "min_odds": a["min_odds"] * b["min_odds"],
            }
        )
    return out
