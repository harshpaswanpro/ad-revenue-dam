"""Write docs/index.html: one self-contained page, a dam where each gate is a website and the water is its ads."""

import json
from pathlib import Path

from .reports import tidy
from .source import SQL


def page_data(found: dict, cfg: dict) -> dict:
    days = sorted({r["day"] for r in found["daily"]})
    at = {(r["site"], r["day"]): r["income"] for r in found["daily"]}
    return tidy({
        "sites": [{**r, "steps": found["month"].get(r["site"], []), "daily": [at.get((r["site"], d)) for d in days],
                   "buyers": {b["buyer"]: [b["views"], b["income"]] for b in found["site_buyers"] if b["site"] == r["site"]}} for r in sorted(found["sites"], key=lambda r: r["site"])],
        "days": days, "buyers": found["buyers"], "unpaid": found["unpaid"], "plans": found["plans"], "attention": found["attention"], "attention_by_site": found["attention_by_site"],
        "weeks": found["weeks"], "trials": found["trials"], "alarms": len(found["alarms"]), "limit": cfg["alarm"]["limit"],
        "step": cfg["step"], "highest": cfg["highest"], "most_lost": cfg["most_lost"], "sql": SQL,
    })


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("site.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
