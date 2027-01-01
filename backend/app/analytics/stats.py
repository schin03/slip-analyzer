"""The stats we rate, and their tuned settings (`backtest --tune`)."""

from app.analytics.model import Params

STATS = {
    "points": ("points",),
    "rebounds": ("rebounds",),
    "assists": ("assists",),
    "threes": ("threes",),
    "pra": ("points", "rebounds", "assists"),
}

PARAMS: dict[str, Params] = {
    "points": Params(5, 8, 25, 3.0122, 0.0),
    "rebounds": Params(5, 15, 50, 1.2743, 0.01134),
    "assists": Params(3, 8, 25, 1.2511, 0.00893),
    "threes": Params(5, 15, 50, 1.1722, 0.0),
    "pra": Params(3, 8, 25, 3.0013, 0.0),
}
