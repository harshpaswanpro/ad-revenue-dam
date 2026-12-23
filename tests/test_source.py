import hashlib
import zipfile

import duckdb
import pytest
from conftest import make_rows, write_file

from dam import source


def test_cleaning_counts_what_it_leaves_out(loaded):
    c, checks = loaded
    assert checks["negative_income"] == 1 and checks["no_views"] == 1 and checks["income_without_views"] == 0
    assert checks["income_left_out"] == pytest.approx(-0.1)
    assert c.execute("select min(income), min(views) from ads").fetchone() == (0.0, 200.0)


def test_only_lines_that_never_earn_are_house_ads(loaded):
    c, _ = loaded
    assert c.execute("select distinct buyer from ads where house").fetchall() == [(30,)]


def test_sites_and_buyers(loaded):
    c, _ = loaded
    sites = {r["site"]: r for r in source.rows(c, "sites")}
    assert sites[1]["views"] == 1700 * 28 and sites[1]["unpaid"] == 200 * 28 and sites[1]["income"] == pytest.approx(70)
    assert sites[2]["income"] == pytest.approx(4.5 * 27 + 1.8) and sites[2]["unpaid"] == 0
    buyers = source.rows(c, "buyers")
    assert [b["buyer"] for b in buyers] == [10, 20] and sum(b["share"] for b in buyers) == pytest.approx(100)


def test_price_steps_keep_all_paid_income(loaded):
    c, _ = loaded
    steps = source.rows(c, "price_steps", test_from="2019-06-22", step=0.05, steps=200)
    assert sum(r["income"] for r in steps) == pytest.approx(sum(r["income"] for r in source.rows(c, "sites")))
    assert {r["step"] for r in steps if r["site"] == 1} == {20, 40}
    top = source.rows(c, "price_steps", test_from="2019-06-22", step=0.05, steps=30)
    assert max(r["step"] for r in top) == 30


def table(rows):
    c = duckdb.connect()
    c.execute("create table ads (day date, site int, space int, house boolean, views double, income double, seen double, measured double)")
    c.executemany("insert into ads values (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return c


def test_weeks_split_ads_from_price():
    """Website 1 shows twice the ads at the same price. Website 2 shows the same ads at twice the price."""
    rows = []
    for d in range(3, 17):
        late = d >= 10
        rows += [(f"2019-06-{d:02d}", 1, 1, False, 2000 if late else 1000, 4 if late else 2, 1, 1), (f"2019-06-{d:02d}", 2, 1, False, 1000, 6 if late else 3, 1, 1)]
    a, b = source.rows(table(rows), "weeks")
    assert (a["from_views"], a["from_price"]) == pytest.approx((14, 0)) and (b["from_views"], b["from_price"]) == pytest.approx((0, 21))


def test_weeks_leave_out_short_weeks():
    assert source.rows(table([(f"2019-06-{d:02d}", 1, 1, False, 1000, 2, 1, 1) for d in range(3, 16)]), "weeks") == []


def test_a_network_pattern_can_reverse_inside_websites():
    """Website 2 is seen more and pays more, yet inside each website the ads seen more pay less."""
    rows = [("2019-06-03", s, i, False, 10000, 10 * (s * 10 - i), 100 * (s * 40 - 30 + i), 10000) for s in (1, 2) for i in range(6)]
    c = table(rows)
    bands = source.rows(c, "attention")
    assert bands[0]["price"] < bands[-1]["price"]
    assert [r["match"] for r in source.rows(c, "attention_by_site", busy=5000)] == pytest.approx([-1, -1])
    assert source.rows(c, "attention_by_site", busy=20000) == []


@pytest.mark.parametrize("change, words", [
    (lambda r: [], "no rows"),
    (lambda r: [*r, [*r[0][:13], -50.0, *r[0][14:]]], "changed total income"),
])
def test_load_refuses_a_bad_file(tmp_path, change, words):
    write_file(tmp_path / "x.csv", change(make_rows()))
    with pytest.raises(ValueError, match=words):
        source.load(tmp_path / "x.csv")


def test_load_names_a_missing_column(tmp_path):
    (tmp_path / "x.csv").write_text("date,site_id\n2019-06-03,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="total_revenue"):
        source.load(tmp_path / "x.csv")


def test_fetch_checks_the_fingerprint(tmp_path):
    pack, out = tmp_path / "a.zip", tmp_path / "data" / "x.csv"
    with zipfile.ZipFile(pack, "w") as z:
        z.writestr("Dataset.csv", "a,b\n1,2\n")
    with pytest.raises(ValueError, match="does not match"):
        source.fetch(pack.as_uri(), "Dataset.csv", "0" * 64, out)
    assert list(out.parent.iterdir()) == []
    good = hashlib.sha256(b"a,b\n1,2\n").hexdigest()
    source.fetch(pack.as_uri(), "Dataset.csv", good, out)
    assert out.read_bytes() == b"a,b\n1,2\n" and len(list(out.parent.iterdir())) == 1
    pack.unlink()
    source.fetch(pack.as_uri(), "Dataset.csv", good, out)  # already here, so nothing is downloaded
