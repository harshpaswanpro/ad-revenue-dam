"""A small made-up ad income file in the same format as the real one, with known answers planted in it."""

import csv
from datetime import date, timedelta

import pytest

from dam import source

HEAD = [
    "date", "site_id", "ad_type_id", "geo_id", "device_category_id", "advertiser_id", "order_id", "line_item_type_id", "os_id", "integration_type_id",
    "monetization_channel_id", "ad_unit_id", "total_impressions", "total_revenue", "viewable_impressions", "measurable_impressions", "revenue_share_percent",
]
FIRST, DAYS, SITES = date(2019, 6, 3), 28, (1, 2, 3, 4)
PAID, HOUSE = 4, 9
BROKEN = (2, date(2019, 6, 24))  # this website loses 60% of its income on this day


def row(day, site, buyer, line, views, income):
    return [f"{day} 00:00:00", site, 1, 1, 1, buyer, 1, line, 1, 1, 1, 100 * site + buyer, views, income, views // 2, views, 1]


def make_rows(broken=BROKEN):
    """Buyer 10 pays 2 for 1,000 views on website 1, 4 on website 2 and so on. Buyer 20 pays 1 everywhere. Website 1 also shows 200 house ads a day."""
    out = []
    for i in range(DAYS):
        day = FIRST + timedelta(days=i)
        for s in SITES:
            left = 0.4 if (s, day) == broken else 1.0
            out += [row(day, s, 10, PAID, 1000, 2.0 * s * left), row(day, s, 20, PAID, 500, 0.5 * left)]
        out.append(row(day, 1, 30, HOUSE, 200, 0.0))
    return [*out, row(FIRST, 1, 10, PAID, 10, -0.1), row(FIRST, 1, 10, PAID, 0, 0.0)]


def write_file(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([HEAD, *rows])


@pytest.fixture(scope="session")
def loaded(tmp_path_factory):
    path = tmp_path_factory.mktemp("data") / "small.csv"
    write_file(path, make_rows())
    return source.load(path)
