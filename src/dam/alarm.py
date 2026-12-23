"""Warn when one website's income drops more than its past and its neighbours explain."""

from datetime import timedelta
from statistics import median


def expected(series: dict, site: int, day) -> float | None:
    """The usual income for this weekday, moved by how the other websites are doing today."""

    def usual(s: int) -> float | None:
        past = [series[s][d] for w in (1, 2, 3) if (d := day - timedelta(weeks=w)) in series[s]]
        return median(past) if past else None

    mine = usual(site)
    others = [series[s][day] / u for s in series if s != site and day in series[s] and (u := usual(s))]
    return mine * median(others) if mine and others else None


def ratios(series: dict) -> list[dict]:
    out = []
    for site in series:
        for day, income in series[site].items():
            if e := expected(series, site, day):
                out.append({"site": site, "day": day, "income": income, "expected": e, "ratio": income / e})
    return out


def trial(found: list[dict], limit: float, drop: float) -> dict:
    """Pretend each website-day lost `drop` of its income, one at a time, and count how many would ring the alarm."""
    n = len(found)
    return {
        "limit": limit, "drop": drop, "days": n,
        "caught": sum(x["ratio"] * (1 - drop) < 1 - limit for x in found) / n,
        "rang_anyway": sum(x["ratio"] < 1 - limit for x in found),
    }
