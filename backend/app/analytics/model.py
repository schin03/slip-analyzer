"""Project one player's stat and rate any line (ADR-0003).

Pure functions: the caller passes only games played before the one being predicted.
"""

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

MIN_GAMES = 15
MIN_MINUTES = 20.0
MAX_HISTORY = 100  # older games carry almost no weight
MIN_EDGE = 0.04
SINGLE_ODDS = (1.6, 2.5)


@dataclass(frozen=True)
class Params:
    minutes_half_life: float  # in games
    rate_half_life: float
    prior_minutes: float  # weight of the position average, in minutes played
    var_linear: float  # variance = var_linear * mean + var_square * mean^2
    var_square: float


@dataclass(frozen=True)
class Projection:
    mean: float
    minutes: float
    variance: float


def weights(count: int, half_life: float) -> list[float]:
    """One weight per game, oldest first; the newest game weighs 1."""
    return [0.5 ** ((count - 1 - i) / half_life) for i in range(count)]


def project(
    history: Sequence[tuple[float, float]], prior_rate: float, params: Params
) -> Projection:
    """history is (minutes, stat) for games actually played, oldest first."""
    if not history:
        raise ValueError("no games to project from")
    recent = history[-MAX_HISTORY:]
    minute_weights = weights(len(recent), params.minutes_half_life)
    minutes = sum(w * m for w, (m, _) in zip(minute_weights, recent, strict=True)) / sum(
        minute_weights
    )
    rate_weights = weights(len(recent), params.rate_half_life)
    played = sum(w * m for w, (m, _) in zip(rate_weights, recent, strict=True))
    scored = sum(w * s for w, (_, s) in zip(rate_weights, recent, strict=True))
    rate = (scored + params.prior_minutes * prior_rate) / (played + params.prior_minutes)
    mean = minutes * rate
    return Projection(mean, minutes, variance(mean, params))


def variance(mean: float, params: Params) -> float:
    return params.var_linear * mean + params.var_square * mean * mean


def min_odds(probability: float) -> float | None:
    """Lowest decimal odds still worth taking, or None if no price would leave enough edge."""
    if probability - MIN_EDGE <= 0:
        return None
    return 1 / (probability - MIN_EDGE)


def half_line(value: float) -> float:
    return math.floor(value) + 0.5


def median_line(history: Sequence[tuple[float, float]]) -> float:
    """Stand-in for a book's line: the median of the last 10 games, on a half point."""
    return half_line(statistics.median(stat for _, stat in history[-10:]))


def chances(mean: float, var: float, line: float) -> tuple[float, float]:
    """Probability of going over the line, and of landing exactly on it (a push).

    Negative binomial, or Poisson when the variance is not above the mean.
    "X+" is over X - 0.5.
    """
    if mean <= 0:
        return (1.0 if line < 0 else 0.0), (1.0 if line == 0 else 0.0)
    if var > mean * 1.0001:
        size = mean * mean / (var - mean)
        term = (size / (size + mean)) ** size

        def step(k: int) -> float:
            return (k + size) / (k + 1) * mean / (size + mean)
    else:
        term = math.exp(-mean)

        def step(k: int) -> float:
            return mean / (k + 1)

    at_or_under, push = 0.0, 0.0
    for k in range(math.floor(line) + 1):
        at_or_under += term
        if k == line:
            push = term
        term *= step(k)
    return max(0.0, 1.0 - at_or_under), push
