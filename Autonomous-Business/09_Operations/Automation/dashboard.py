"""Rebuild the executive dashboard from the CRM, ledger and today's daily check. Never fills gaps with estimates."""
import csv, datetime, html, pathlib
from zoneinfo import ZoneInfo
from openpyxl import load_workbook

ROOT = pathlib.Path(__file__).resolve().parents[2]
crm = list(csv.DictReader((ROOT / "06_Sales/CRM.csv").open()))
book = load_workbook(ROOT / "08_Finance/Actuals_Ledger.xlsx", read_only=True)
total = lambda sheet, col: sum(r[col] or 0 for r in book[sheet].iter_rows(min_row=2, values_only=True) if len(r) > col)
collected, spent = total("Revenue", 6), total("Expenses", 3)
sent = [r for r in crm if r["sent_date"]]
stage = lambda *s: sum(r["stage"] in s for r in crm)
paying = stage("Paid", "Delivered", "Monthly plan")
rate = lambda a, b: f"{a / b:.0%}" if b else "No data yet"
tiles = [("Revenue collected", f"${collected:,.0f}"), ("Monthly recurring revenue", f"${299 * stage('Monthly plan'):,.0f}"),
         ("Cash result", f"${collected - spent:,.0f}"), ("Paying customers", paying)]
rows = {
    "Sales": [("Firms in database", len(crm)), ("Qualified: broker confirmed, contact found", sum(r["tier"] in "AB" for r in crm)), ("Emails sent", len(sent)),
              ("Reply rate", rate(sum(bool(r["reply"]) for r in sent), len(sent))), ("Paid conversion", rate(paying, len(sent)))],
    "Money": [("Spent", f"${spent:,.0f}"), ("Customer acquisition cost", "No data yet" if not paying else f"${spent / paying:,.0f}"),
              ("Lifetime value", "No data yet"), ("Churn", "No data yet"), ("Website visits", "Not measured; site is not public")],
}
now = datetime.datetime.now(ZoneInfo("Asia/Seoul"))
daily = sorted((ROOT / "12_Reporting/Daily").glob("*.md"))
health = f"{daily[-1].stem}: {'FAIL' if 'FAIL' in daily[-1].read_text() else 'all checks passed'}" if daily else "Not run"
e = lambda x: html.escape(str(x))
table = lambda t, rs: f"<h2>{t}</h2><table>" + "".join(f"<tr><th scope=row>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in rs) + "</table>"
out = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>PencilScreen dashboard</title>
<style>:root{{color-scheme:light dark;--i:light-dark(#23252b,#eceef2);--m:light-dark(#5a5f6b,#a9afbb);--l:light-dark(#d9dce1,#3b3f48)}}
body{{font:16px/1.5 system-ui,sans-serif;color:var(--i);background:light-dark(#fff,#1b1d22);max-width:60rem;margin:0 auto;padding:2rem 1rem}}
h1{{font-size:1.6rem;margin:0}}h2{{font-size:1.1rem;margin:2rem 0 .5rem}}p{{color:var(--m)}}
dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1.5rem;margin:2rem 0}}dt{{color:var(--m)}}dd{{margin:0;font-size:2rem;font-weight:650}}
table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;font-weight:400;padding:.5rem 0;border-top:1px solid var(--l)}}td{{text-align:right;font-variant-numeric:tabular-nums}}</style>
<h1>PencilScreen</h1><p>Actual results only, updated {now:%Y-%m-%d %H:%M} KST. Forecasts are in the financial model.</p>
<dl>{"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in tiles)}</dl>
{"".join(table(k, v) for k, v in rows.items())}{table("Operations", [("Last daily check", health), ("Reports delivered", stage("Delivered", "Monthly plan"))])}</html>"""
(ROOT / "00_Executive/Executive_Dashboard.html").write_text(out)
print("dashboard updated;", ", ".join(f"{a} {b}" for a, b in tiles))
