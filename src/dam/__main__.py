"""dam fetch: download the ad income file. dam run: analyse it. dam watch: list the alarms and stop with an error if there are any on the last day."""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from . import source, study

log = logging.getLogger("dam")


def settings(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    if cfg["step"] <= 0 or cfg["steps"] < 1 or cfg["highest"] <= 0 or not 0 <= cfg["most_lost"] <= 1 or min(cfg["show_headroom"]) < 0 or not 0 < cfg["alarm"]["limit"] < 1:
        raise ValueError("config.yml: check step, steps, highest, most_lost, show_headroom and alarm limit")
    return cfg


def run(root: Path) -> dict:
    from . import charts, reports, site  # slow to load, and only needed here

    cfg = settings(root)
    c, checks = source.load(root / cfg["data"]["file"])
    found = study.run(c, checks, cfg)
    reports.write(root / "reports", found)
    charts.draw(found, root / "assets")
    site.write_page(root / "docs" / "index.html", site.page_data(found, cfg))
    log.info("biggest buyer: %.0f%% of income; %s views earned nothing; %d alarms", found["buyers"][0]["share"], f"{found['unpaid']['views']:,}", len(found["alarms"]))
    return found


def watch(root: Path) -> bool:
    cfg = settings(root)
    c, checks = source.load(root / cfg["data"]["file"])
    found = study.run(c, checks, cfg)
    last = max(r["day"] for r in found["daily"])
    for x in found["alarms"]:
        log.warning("%s website %s earned %.2f, %.0f%% below the expected %.2f", x["day"], x["site"], x["income"], 100 * (1 - x["ratio"]), x["expected"])
    return any(x["day"] == last for x in found["alarms"])


def main() -> None:
    p = argparse.ArgumentParser(prog="dam", description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="folder with config.yml")
    p.add_argument("command", choices=["fetch", "run", "watch"])
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    try:
        if a.command == "fetch":
            d = settings(a.root)["data"]
            source.fetch(d["url"], d["member"], d["sha256"], a.root / d["file"])
            log.info("the data is ready")
        elif a.command == "run":
            run(a.root)
        elif watch(a.root):
            sys.exit(2)
    except (OSError, ValueError) as e:
        log.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
