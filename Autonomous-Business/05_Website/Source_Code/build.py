"""Builds the static site: python build.py [--production] outdir. Production refuses to build with owner details missing."""
import json, pathlib, re, shutil, subprocess, sys, html
H = pathlib.Path(__file__).parent; C = json.loads((H / "config.json").read_text()); prod = "--production" in sys.argv
out = pathlib.Path([a for a in sys.argv[1:] if not a.startswith("--")][0]); out.mkdir(parents=True, exist_ok=True)
miss = [k for k in ("contactEmail", "orderUrl", "legalSeller") if not C[k]]
if prod and miss: sys.exit(f"Not ready for production. Set in config.json: {', '.join(miss)}")
LOGO = '<svg viewBox="0 0 48 30" width="42" height="26" aria-hidden="true" style="width:42px"><path d="M2 24H46" stroke="#1f2126" stroke-width="3" stroke-linecap="round"/><g transform="translate(13 22) rotate(-58)"><path d="M0 0 7-4V4Z" fill="#1f2126"/><path d="M7-4 11-5V5L7 4Z" fill="#fff"/><rect x="11" y="-5" width="15" height="10" fill="#1f2126"/><rect x="26" y="-5" width="4" height="10" fill="#c4473f"/></g></svg>'
arts = ["dscr-125-initial-acquisition", "add-backs-sba-lenders-cut", "seller-note-standby-equity", "7a-small-business-acquisition", "quality-of-earnings-3-million"]
esc = html.escape
order = f'<a class="btn" href="{esc(C["orderUrl"])}">Order</a>' if C["orderUrl"] else '<span class="btn q" aria-disabled="true">Orders open at launch</span>'
line = f'Questions first? Write to <a href="mailto:{esc(C["contactEmail"])}">{esc(C["contactEmail"])}</a>.' if C["contactEmail"] else "Preview build. Ordering and contact details are switched on at launch."
def page(title, desc, body, script=""):
    seller = esc(C["legalSeller"]) if C["legalSeller"] else "Preview build"
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title><meta name="claude:search" content="{esc(desc)}"><meta name="description" content="{esc(desc)}"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;800&display=swap"><link rel="stylesheet" href="style.css"></head><body>
<nav><a class="logo" href="index.html">{LOGO}PencilScreen</a><a href="index.html#report">The report</a><a href="index.html#pricing">Pricing</a><a href="index.html#rules">SBA rules</a><a href="index.html#faq">Questions</a></nav><main>{body}</main>
<footer class="band"><div class="cols"><div><b>PencilScreen</b><br>{seller}<p style="margin-top:8px">Not affiliated with the SBA. Not a lender, CPA firm, law firm or valuation firm.</p></div><div><a href="sample-report.html">Sample report</a><a href="intake-template.xlsx" download>Intake workbook</a></div><div><a href="privacy.html">Privacy</a><a href="terms.html">Terms</a><a href="refunds.html">Refunds</a></div></div></footer>{script}</body></html>'''
def md(name):
    t = (H.parent / "Content" / f"{name}.md").read_text(); first, rest = t.split("\n", 1); title = first.lstrip("# ").strip(); desc = rest.strip().split("\n")[0]
    return title, desc, subprocess.run(["pandoc", "-f", "markdown", "-t", "html"], input=t, capture_output=True, text=True, check=True).stdout
guides = ""
for a in arts:
    t, d, b = md(a); guides += f'<div><h3><a href="{a}.html">{esc(t)}</a></h3><p>{esc(d)}</p></div>'
    (out / f"{a}.html").write_text(page(t, d, f'<div class="band"><article>{b}<p class="note">Source: <a href="{esc(C["sop"])}">SBA SOP 50 10 8.1, Appendix 15</a>, read December 27, 2026. General information, not legal or lending advice.</p><p><a class="btn" href="index.html">Test a deal</a></p></article></div>'))
for a in ("privacy", "terms", "refunds"):
    t, d, b = md(a)
    if prod and "draft" in t.lower(): sys.exit(f"{a}.md is still marked as a draft")
    (out / f"{a}.html").write_text(page(t, d, f'<div class="band"><article>{b}</article></div>'))
ix = (H / "index.body.html").read_text()
for k, v in {**{k: str(v) for k, v in C["prices"].items()}, "order": order, "orderline": line, "guides": guides, "sop": esc(C["sop"]), "vetnotice": esc(C["veteranNotice"])}.items(): ix = ix.replace(f"@{k}@", v)
(out / "index.html").write_text(page("PencilScreen", "Tests whether a small-business purchase price meets SBA 7(a) coverage and equity rules. Enter price, earnings and add-backs to see debt service coverage, the highest price that works and rule conflicts. A deal calculator with pricing, a sample report and guides.", ix, '<script type="module" src="tool.js"></script>'))
P = H.parents[1] / "03_Product"; shutil.copy(P / "Source_Code/engine.mjs", out / "engine.mjs"); shutil.copy(H / "style.css", out); shutil.copy(H / "tool.js", out); shutil.copy(P / "Documentation/PencilScreen_intake_template.xlsx", out / "intake-template.xlsx")
s = (P / "Documentation/sample_output/memo.html").read_text(); s = re.sub(r"<!doctype html><meta charset=utf-8><title>.*?</title>", '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Sample report</title><meta name="claude:search" content="A sample PencilScreen report for a fictional company, showing coverage, funding, adjusted earnings, findings and a document list."><meta name="viewport" content="width=device-width,initial-scale=1">', s)
s = s.replace("</style>", ":root{color-scheme:light}@media screen{html{background:#fff}body{max-width:860px;margin:auto;padding:20px;font-size:16px}table{font-size:14px}small{font-size:14px}}@media(max-width:560px){.f{grid-template-columns:1fr;gap:2px}td,th{padding:5px 3px;font-size:12.5px;overflow-wrap:anywhere}}</style></head><body>") + '<p><a href="index.html">Back to PencilScreen</a></p></body></html>'
(out / "sample-report.html").write_text(s); print("built", len(list(out.iterdir())), "files;", "missing: " + ", ".join(miss) if miss else "complete")
