"""Turn the SQL results into the findings used by the reports, the charts and the page."""

from collections import defaultdict

from . import alarm, gates, source


def group(steps: list[dict], keys: tuple, later: bool | None = None) -> dict:
    """{key: [[views, income] for each price step]}"""
    out: dict = defaultdict(lambda: defaultdict(lambda: [0, 0.0]))
    for r in steps:
        if later is None or r["later"] == later:
            cell = out[tuple(r[k] for k in keys)][r["step"]]
            cell[0] += r["views"]
            cell[1] += r["income"]
    return {k: [v[s] for s in sorted(v)] for k, v in sorted(out.items())}


def total(results: list[dict]) -> float:
    now = sum(o["now"] for o in results)
    return 100 * (sum(o["income"] for o in results) / now - 1) if now else 0.0


def plan(steps: list[dict], keys: tuple, choices: list[float], headroom: float, most_lost: float) -> dict:
    """Choose minimums on the early days and check them on the later days, which had no say in the choice."""
    early, late = group(steps, keys, False), group(steps, keys, True)
    chosen = {k: gates.best(s, choices, headroom, most_lost) for k, s in early.items()}
    both = [k for k in chosen if k in late]
    return {
        "headroom": headroom, "places": len(both), "raised": sum(chosen[k] > 0 for k in both),
        "early": total([gates.outcome(early[k], chosen[k], headroom) for k in both]),
        "later": total([gates.outcome(late[k], chosen[k], headroom) for k in both]),
        "later_if_nobody_pays": total([gates.outcome(late[k], chosen[k], 0.0) for k in both]),
        "minimums": {str(k[0]): m for k, m in chosen.items()} if len(keys) == 1 else None,
    }


def run(c, checks: dict, cfg: dict) -> dict:
    sites, daily = source.rows(c, "sites"), source.rows(c, "daily")
    steps = source.rows(c, "price_steps", test_from=cfg["test_from"], step=cfg["step"], steps=cfg["steps"])
    choices = [round(cfg["step"] * i, 4) for i in range(1, round(cfg["highest"] / cfg["step"]) + 1)]
    series: dict = defaultdict(dict)
    for r in daily:
        series[r["site"]][r["day"]] = r["income"]
    found = alarm.ratios(series)
    limit = cfg["alarm"]["limit"]
    paid_price = {r["site"]: 1000 * r["income"] / (r["views"] - r["unpaid"]) for r in sites if r["views"] > r["unpaid"]}
    month = group(steps, ("site",))
    return {
        "checks": checks,
        "sites": sites,
        "buyers": source.rows(c, "buyers"),
        "site_buyers": source.rows(c, "site_buyers"),
        "unpaid": {"views": sum(r["unpaid"] for r in sites), "most": sum(r["unpaid"] * paid_price.get(r["site"], 0) / 1000 for r in sites)},
        "attention": source.rows(c, "attention"),
        "attention_by_site": source.rows(c, "attention_by_site", busy=cfg["busy"]),
        "month": {k[0]: v for k, v in month.items()},
        "plans": {name: [plan(steps, keys, choices, h, cfg["most_lost"]) for h in cfg["show_headroom"]] for name, keys in {"website": ("site",), "ad space": ("site", "space")}.items()},
        "daily": daily,
        "alarms": sorted((x for x in found if x["ratio"] < 1 - limit), key=lambda x: (x["day"], x["site"])),
        "trials": [alarm.trial(found, limit, d) for d in cfg["alarm"]["trials"]],
        "weeks": source.rows(c, "weeks"),
    }
