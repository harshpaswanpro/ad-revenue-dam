"""Load the ad income file, check it and make the clean table. All of the reporting is SQL, in queries.sql."""

import hashlib
import logging
import re
import urllib.request
import zipfile
from pathlib import Path

import duckdb

log = logging.getLogger("dam")
COLUMNS = {
    "date", "site_id", "geo_id", "device_category_id", "advertiser_id", "order_id", "line_item_type_id", "os_id", "ad_unit_id",
    "total_impressions", "total_revenue", "viewable_impressions", "measurable_impressions", "revenue_share_percent",
}


def queries() -> dict[str, str]:
    text = Path(__file__).with_name("queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\n", text, flags=re.M)[1:]
    return {name: sql.strip() for name, sql in zip(parts[::2], parts[1::2], strict=True)}


SQL = queries()


def fingerprint(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url: str, member: str, sha256: str, out: Path) -> None:
    if out.exists() and fingerprint(out) == sha256:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    pack, part = out.with_name(out.name + ".zip"), out.with_name(out.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=60) as r, pack.open("wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        with zipfile.ZipFile(pack) as z, z.open(member) as r, part.open("wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
        if (got := fingerprint(part)) != sha256:
            raise ValueError(f"the download does not match the expected file: {got}")
        part.replace(out)
    finally:
        pack.unlink(missing_ok=True)
        part.unlink(missing_ok=True)


def rows(c: duckdb.DuckDBPyConnection, name: str, **values) -> list[dict]:
    got = c.execute(SQL[name], values or None)
    names = [x[0] for x in got.description]
    return [dict(zip(names, r, strict=True)) for r in got.fetchall()]


def load(path: Path) -> tuple[duckdb.DuckDBPyConnection, dict]:
    if not path.exists():
        raise ValueError("the data is not here yet: run 'dam fetch' first")
    c = duckdb.connect()
    c.execute("create table raw as select * from read_csv('" + path.as_posix().replace("'", "''") + "', header=true)")
    if missing := COLUMNS - {r[0] for r in c.execute("describe raw").fetchall()}:
        raise ValueError(f"the file has no column {', '.join(sorted(missing))}")
    if not c.execute("select count(*) from raw").fetchone()[0]:
        raise ValueError("the file has no rows")
    checks = rows(c, "checks")[0]
    c.execute(SQL["clean"])
    before, after = (c.execute(q).fetchone()[0] for q in ("select sum(total_revenue) from raw", "select sum(income) from ads"))
    checks["income_left_out"] = round(before - after, 4)
    if abs(before - after) > 0.001 * abs(before):
        raise ValueError(f"cleaning changed total income from {before:.2f} to {after:.2f}")
    log.info("%s rows, %.2f income, %.4f left out by cleaning", f"{checks['rows']:,}", after, checks["income_left_out"])
    return c, checks
