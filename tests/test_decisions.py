from datetime import date, timedelta

import pytest
from conftest import BROKEN, SITES

from dam import alarm, gates, source, study

CHOICES = [round(0.05 * i, 2) for i in range(1, 101)]


def test_outcome_by_hand():
    # 1,000 ads at 1.00, 1,000 at 1.60 and 1,000 at 3.00, with a minimum of 2.00 and buyers who would pay 25% more
    o = gates.outcome([[1000, 1.0], [1000, 1.6], [1000, 3.0], [0, 0.0]], 2.0, 0.25)
    assert o == {"views": 3000, "now": pytest.approx(5.6), "income": pytest.approx(5.0), "untouched": 1000, "raised": 1000, "lost": 1000}
    assert gates.change([[1000, 1.0], [1000, 1.6], [1000, 3.0]], 2.0, 0.25) == pytest.approx(100 * (5 / 5.6 - 1))
    assert gates.change([], 2.0, 0.25) == 0


def test_no_minimum_changes_nothing():
    steps = [[1000, 1.0], [500, 2.0]]
    o = gates.outcome(steps, 0, 0)
    assert o["income"] == o["now"] and o["lost"] == 0


def test_best_finds_a_planted_minimum():
    steps = [[1000, 1.0], [1000, 4.0]]
    assert gates.best(steps, CHOICES, 1.0, 0.1) == 2.0  # the cheap ads would pay up to 2.00
    assert gates.best(steps, CHOICES, 0.0, 0.1) == 0.0  # nobody pays more, so leave it open


def test_best_respects_the_limit_on_unsold_ads():
    steps = [[1000, 0.1], [1000, 2.0]]
    assert gates.best(steps, CHOICES, 0.5, 0.6) == 3.0
    assert gates.best(steps, CHOICES, 0.5, 0.4) == 0.15


def test_plan_is_judged_on_days_it_never_saw():
    """Early on, the cheap ads can be pushed up. Later they are cheaper still, so the same minimum loses them."""
    steps = [{"site": 1, "later": late, "step": s, "views": 1000, "income": r} for late, s, r in [(False, 20, 1.0), (False, 80, 4.0), (True, 10, 0.5), (True, 80, 4.0)]]
    p = study.plan(steps, ("site",), CHOICES, 1.0, 0.5)
    assert p["minimums"] == {"1": 2.0} and p["raised"] == 1
    assert p["early"] == pytest.approx(20) and p["later"] == pytest.approx(100 * (4 / 4.5 - 1)) and p["later_if_nobody_pays"] == p["later"]


def series(loaded):
    out = {}
    for r in source.rows(loaded[0], "daily"):
        out.setdefault(r["site"], {})[r["day"]] = r["income"]
    return out


def test_alarm_rings_only_for_the_broken_website(loaded):
    found = alarm.ratios(series(loaded))
    assert len(found) == 21 * len(SITES)
    low = [x for x in found if x["ratio"] < 0.65]
    assert [(x["site"], x["day"]) for x in low] == [BROKEN] and low[0]["ratio"] == pytest.approx(0.4) and low[0]["expected"] == pytest.approx(4.5)


def test_alarm_stays_quiet_when_everyone_drops():
    first = date(2019, 6, 3)
    s = {k: {first + timedelta(days=i): (5.0 if i == 20 else 10.0) * k for i in range(21)} for k in (1, 2, 3)}
    assert all(x["ratio"] == pytest.approx(1) for x in alarm.ratios(s))


def test_alarm_needs_a_past():
    day = date(2019, 6, 3)
    assert alarm.expected({1: {day: 5.0}, 2: {day: 5.0}}, 1, day) is None


def test_trials_count_what_would_ring(loaded):
    found = alarm.ratios(series(loaded))
    assert alarm.trial(found, 0.35, 0.5)["caught"] == 1
    small = alarm.trial(found, 0.35, 0.3)
    assert small["caught"] == pytest.approx(1 / 84) and small["rang_anyway"] == 1 and small["days"] == 84
