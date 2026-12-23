import csv
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pytest
import yaml
from conftest import make_rows, write_file
from openpyxl import load_workbook

from dam import site
from dam.__main__ import run, settings

ROOT = Path(__file__).parents[1]
CFG = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))


def project(root, rows):
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.yml").write_text(yaml.safe_dump({**CFG, "data": {**CFG["data"], "file": "data/small.csv"}}), encoding="utf-8")
    if rows:
        write_file(root / "data" / "small.csv", rows)
    return root


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = project(tmp_path_factory.mktemp("project"), make_rows())
    return root, run(root)


def test_run_finds_the_planted_answers(made):
    _, found = made
    assert found["unpaid"]["views"] == 5600 and found["unpaid"]["most"] == pytest.approx(5.6 * 70 / 42)
    assert [(x["site"], x["day"]) for x in found["alarms"]] == [(2, date(2019, 6, 24))]
    assert all(len(p) == len(CFG["show_headroom"]) for p in found["plans"].values())


def test_run_writes_everything(made):
    root, _ = made
    for name in ("reports/summary.json", "reports/minimum_prices.csv", "reports/ad_income.xlsx", "assets/minimums.png", "assets/buyers.png", "assets/visibility.png", "docs/index.html"):
        assert (root / name).stat().st_size > 100, name
    assert "month" not in json.loads((root / "reports/summary.json").read_text(encoding="utf-8"))
    with (root / "reports/minimum_prices.csv").open(encoding="utf-8", newline="") as f:
        assert len(list(csv.DictReader(f))) == 2 * len(CFG["show_headroom"])


def test_workbook_uses_live_formulas(made):
    book = load_workbook(made[0] / "reports/ad_income.xlsx")
    assert book.sheetnames == ["Websites", "Buyers", "Week changes", "Alarms"]
    ws = book["Websites"]
    assert ws["D6"].value == "=SUM(D2:D5)" and ws["E2"].value.startswith("=IF(B2=0") and ws["A6"].value == "Total"
    assert book["Alarms"]["E2"].value == "=1-C2/D2"


def test_page_holds_the_same_numbers(made):
    root, found = made
    html = (root / "docs/index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", html, re.M).group(1))
    assert [s["site"] for s in data["sites"]] == [1, 2, 3, 4] and data["alarms"] == 1 and data["limit"] == CFG["alarm"]["limit"]
    assert sum(sum(s["daily"]) for s in data["sites"]) == pytest.approx(sum(s["income"] for s in found["sites"]))
    assert not re.search(r"<(script|link|img)[^>]+(src|href)=", html), "the page must not load anything from elsewhere"


def test_page_data_cannot_end_the_script(tmp_path):
    site.write_page(tmp_path / "i.html", {"x": "</script><b>"})
    assert "</script><b>" not in (tmp_path / "i.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", [{"step": 0}, {"most_lost": 2}, {"show_headroom": [-0.1]}, {"alarm": {"limit": 1, "trials": []}}])
def test_settings_refuse_nonsense(tmp_path, bad):
    (tmp_path / "config.yml").write_text(yaml.safe_dump({**CFG, **bad}), encoding="utf-8")
    with pytest.raises(ValueError, match="config.yml"):
        settings(tmp_path)


def test_watch_command(tmp_path):
    """It ends with 2 when an alarm falls on the last day, so a scheduler can act on it."""
    roots = [project(tmp_path / "today", make_rows((3, date(2019, 6, 30)))), project(tmp_path / "earlier", make_rows()), project(tmp_path / "empty", None)]

    def watch(root):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, "-m", "dam", "--root", str(root), "watch"], capture_output=True, text=True, encoding="utf-8", env=env)

    with ThreadPoolExecutor(3) as pool:
        today, earlier, empty = pool.map(watch, roots)
    assert today.returncode == 2 and "website 3" in today.stdout and "60% below" in today.stdout
    assert earlier.returncode == 0 and "website 2" in earlier.stdout
    assert empty.returncode == 1 and "dam fetch" in empty.stdout and "Traceback" not in empty.stderr
