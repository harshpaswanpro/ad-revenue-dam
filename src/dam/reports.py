"""Write the findings as JSON, CSV and an Excel workbook with live formulas."""

import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def tidy(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [tidy(v) for v in x]
    return x.isoformat() if hasattr(x, "isoformat") else x


def table(book: Workbook, title: str, head: list[str], rows: list[list], formats: dict[int, str], total: list | None = None) -> None:
    ws = book.create_sheet(title)
    ws.append(head)
    for r in rows:
        ws.append(r)
    if total:
        ws.append(total)
        for cell in ws[ws.max_row]:
            cell.font = Font(bold=True)
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="12343B")
    for i, name in enumerate(head, 1):
        letter = get_column_letter(i)
        ws.column_dimensions[letter].width = max(13, len(name) + 3)
        for cell in ws[letter][1:]:
            cell.number_format = formats.get(i, "General")
    ws.freeze_panes = "A2"


def workbook(found: dict, out: Path) -> None:
    book = Workbook()
    book.remove(book.active)
    s, n = found["sites"], len(found["sites"]) + 1
    table(book, "Websites", ["Website", "Ad views", "Unpaid views", "Income", "Price per 1,000", "Share of income"],
          [[r["site"], r["views"], r["unpaid"], r["income"], f"=IF(B{i}=0,0,1000*D{i}/B{i})", f"=D{i}/D${n + 1}"] for i, r in enumerate(s, 2)],
          {2: "#,##0", 3: "#,##0", 4: "#,##0.00", 5: "0.00", 6: "0.0%"},
          ["Total", f"=SUM(B2:B{n})", f"=SUM(C2:C{n})", f"=SUM(D2:D{n})", f"=1000*D{n + 1}/B{n + 1}", f"=SUM(F2:F{n})"])
    b, m = found["buyers"], len(found["buyers"]) + 1
    table(book, "Buyers", ["Buyer", "Ad views", "Income", "Price per 1,000", "Share of income"],
          [[r["buyer"], r["views"], r["income"], f"=1000*C{i}/B{i}", f"=C{i}/SUM(C$2:C${m})"] for i, r in enumerate(b, 2)],
          {2: "#,##0", 3: "#,##0.00", 4: "0.00", 5: "0.0%"})
    table(book, "Week changes", ["Week before", "Week after", "Website", "Income before", "Income after", "From ad views", "From price", "Change"],
          [[r["week_before"], r["week_after"], r["site"], r["income_before"], r["income_after"], r["from_views"], r["from_price"], f"=F{i}+G{i}"] for i, r in enumerate(found["weeks"], 2)],
          {1: "d mmm yyyy", 2: "d mmm yyyy", 4: "#,##0.00", 5: "#,##0.00", 6: "#,##0.00", 7: "#,##0.00", 8: "#,##0.00"})
    table(book, "Alarms", ["Day", "Website", "Income", "Expected", "Below expected"],
          [[x["day"], x["site"], x["income"], x["expected"], f"=1-C{i}/D{i}"] for i, x in enumerate(found["alarms"], 2)],
          {1: "d mmm yyyy", 3: "#,##0.00", 4: "#,##0.00", 5: "0%"})
    book.save(out)


def write(out: Path, found: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in found.items() if k not in ("daily", "month", "weeks", "site_buyers")}
    (out / "summary.json").write_text(json.dumps(tidy(keep), indent=2) + "\n", encoding="utf-8", newline="\n")
    with (out / "minimum_prices.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["set_for_each", "assumed_headroom_%", "places", "places_with_a_minimum", "change_on_early_days_%", "change_on_later_days_%", "later_days_if_nobody_pays_more_%"])
        for name, plans in found["plans"].items():
            for x in plans:
                w.writerow([name, round(100 * x["headroom"]), x["places"], x["raised"], round(x["early"], 2), round(x["later"], 2), round(x["later_if_nobody_pays"], 2)])
    workbook(found, out / "ad_income.xlsx")
