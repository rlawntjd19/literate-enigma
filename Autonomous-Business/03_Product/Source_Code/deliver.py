"""Paid deliverable: python deliver.py intake.xlsx outdir [--sample] [--documents-checked]  ->  workbook, PDF memo, result JSON."""
import sys, json, subprocess, html, pathlib, datetime
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
from intake import read_intake
from workbook import build
VERDICT = {"pencils": ("This deal pencils on the figures supplied", "It meets the minimum using only add-backs graded as fully documented."), "pencils_if_supported": ("It pencils if the paperwork holds", "It meets the minimum only when partly documented add-backs are accepted."),
 "marketed_only": ("It pencils only as marketed", "Coverage falls below the minimum once unsupported add-backs come out."), "does_not_pencil": ("It does not pencil at this price", "Coverage is below the minimum even with every add-back included."),
 "restructure": ("The terms need to change first", "At least one term conflicts with the SBA rules, whatever the coverage.")}

def run_engine(inp):
    r = subprocess.run(["node", str(HERE / "cli.mjs")], input=json.dumps(inp), capture_output=True, text=True, timeout=30)
    if r.returncode: raise RuntimeError(r.stderr)
    return json.loads(r.stdout)

def documents(inp, res):
    d = [("Business tax returns, last three years, all schedules", "The lender compares them with IRS transcripts"), ("Year-end P&L and balance sheet, last three years", "Highest reporting level available is used"),
         ("Interim P&L and balance sheet, with the same period last year", "Required part of the lender's analysis"), ("Business bank statements, last two fiscal years plus the trailing 12 months", "Supports deposits and any cash proof"), ("Current debt schedule", "Shows which debt is paid off and which stays")]
    d += [(f"Support for add-back: {a['name']}", a["reason"] or "Attach the invoice, statement or payroll record") for a in res["earnings"]["addbacks"]]
    if inp["deal"].get("realEstateValue"): d.append(("Real estate appraisal and current lease", "Real estate is taken out of the price at appraised value"))
    if inp["deal"].get("veteranBuyer"): d.append(("Proof of veteran status, and a table of who owns what after closing", "Veterans must own at least half for the wider equity rule"))
    if inp["deal"].get("sellerNote", {}).get("standby") == "full": d.append(("SBA Form 155 or lender equivalent, with a copy of the note", "Needed for a standby note to count as equity"))
    if any("books do not match" in f["title"] for f in res["flags"]): d.append(("Books-to-tax revenue reconciliation", "Explains the difference before the lender asks"))
    if any("bank deposits" in f["title"] for f in res["flags"]): d.append(("Deposit reconciliation by month", "Explains transfers, loans, sales tax and timing"))
    return d

def memo(inp, res, docs, sample, checked=False):
    e, d, S, C = html.escape, inp["deal"], res["structure"], res["cases"]; m = lambda x: ("-" if round(x) < 0 else "") + f"${abs(x):,.0f}"; x = lambda v: "n/a" if v is None else f"{v:.2f}x"
    t, sub = VERDICT[res["verdict"]]; mn = res["min"]; top = max(mn * 1.35, *[(C[k]["dsc"] or 0) for k in C]) or 1; names = [("marketed", "As marketed"), ("documented", "Supported"), ("strict", "Strict")]
    bars = "".join(f'<div class=r><span>{n}</span><i><b class="{"ok" if C[k]["pass"] else "no"}" style="width:{max(0,(C[k]["dsc"] or 0))/top*100:.1f}%"></b><u style="left:{mn/top*100:.1f}%"></u></i><strong>{x(C[k]["dsc"])}</strong></div>' for k, n in names)
    tb = lambda h, rows: "<table><tr>" + "".join(f"<th>{e(c)}" for c in h) + "</tr>" + "".join("<tr>" + "".join(f"<td>{e(str(c))}" for c in r) + "</tr>" for r in rows) + "</table>"
    yl = [y["label"] for y in res["earnings"]["years"]]; Y = res["earnings"]["years"]; ab = lambda k: [m(y[k] - y["reported"] - y["comp"] - y["rent"] - y["buyerEbitda"]) for y in Y]
    lev = {"blocker": "Must change", "fix": "Fix before lender", "watch": "Know this"}
    fl = "".join(f'<section class="f {f["level"]}"><em>{lev[f["level"]]}</em><div><h3>{e(f["title"])}</h3><p>{e(f["detail"])}</p><small>{e(f["cite"])}</small></div></section>' for f in res["flags"])
    return f"""<!doctype html><meta charset=utf-8><title>{e(str(d.get('name')))}</title><style>@page{{size:Letter;margin:16mm}}*{{box-sizing:border-box}}body{{font:10.5pt/1.45 'Liberation Sans',Arial,sans-serif;color:#24262b;margin:0}}
header{{background:#f6be1a;padding:18px 20px;margin-bottom:16px}}h1{{font-size:24pt;line-height:1.05;margin:4px 0}}h2{{font-size:14pt;margin:20px 0 6px;break-after:avoid}}h3{{font-size:10.5pt;margin:0}}p{{margin:3px 0}}small{{color:#5d616b}}
.r{{display:grid;grid-template-columns:90px 1fr 60px;gap:10px;align-items:center;margin:7px 0}}.r i{{position:relative;height:20px;background:#eceae4}}.r b{{position:absolute;inset:0 auto 0 0;background:#24262b}}.r b.no{{background:#e0756f}}.r u{{position:absolute;top:-5px;bottom:-5px;border-left:2px dashed #000}}
table{{width:100%;border-collapse:collapse;margin:6px 0}}td,th{{text-align:right;padding:4px 6px;border-bottom:1px solid #d9d6cd}}td:first-child,th:first-child{{text-align:left}}.t td,.t th{{text-align:left}}tr,.f{{break-inside:avoid}}
.f{{display:grid;grid-template-columns:105px 1fr;gap:10px;padding:7px 0;border-bottom:1px solid #d9d6cd}}em{{font-style:normal;font-weight:700}}.blocker em{{color:#b3261e}}.n{{background:#f3f1ea;padding:10px 12px;margin-top:16px}}</style>
<header>{'<b>Sample report. The company and all figures are fictional.</b><br>' if sample else ''}PencilScreen report for {e(str(d.get('name')))}, {datetime.date.today():%B %-d, %Y}<h1>{t}</h1>{sub}<br><b>{"We compared the add-back grades with the support documents supplied." if checked else "Add-back grades came from the client. We did not review the documents behind them."}</b></header>
<h2>Coverage against the {mn:.2f}x minimum</h2>{bars}<p><small>The dashed line is the SBA minimum for this transaction type. Supported removes undocumented and recurring “one-time” items. Strict keeps only fully documented items. Each uses the better of the last fiscal year or the two-year average.</small></p>
{tb(["", "As marketed", "Supported", "Strict"], [["Earnings used"]+[m(C[k]["bestEarnings"]) for k,_ in names], ["Cushion over the minimum"]+[m(C[k]["cushion"]) for k,_ in names], ["Highest price that still pencils"]+[m(C[k]["maxPrice"]) for k,_ in names], ["Extra equity needed at this price"]+[m(C[k]["equityGap"]) for k,_ in names]])}
<h2>How the deal is funded</h2>{tb(["Item","Amount"], [["Total project cost", m(S["uses"])],["Required equity injection", m(S["required"])],["Buyer cash", m(S["cash"])],["Seller note"+(" (full standby)" if S["standby"] else ""), m(S["noteAmt"])],[f"7(a) loan, {S['term']} years at {d['rate']:.2%}", m(S["loan"])],["Total yearly debt service", m(S["totalDS"])]])}
<h2>From tax return to adjusted earnings</h2>{tb([""]+yl, [["Reported EBITDA"]+[m(y["reported"]) for y in Y],["Owner pay above the new owner's salary"]+[m(y["comp"]) for y in Y],*[[t]+[m(y[k]) for y in Y] for t,k in [("Rent on real estate being bought","rent"),("Buyer's own EBITDA","buyerEbitda")] if any(y[k] for y in Y)],["Add-backs, as marketed"]+ab("marketed"),["Add-backs, supported"]+ab("documented"),["Adjusted EBITDA, supported"]+[m(y["documented"]) for y in Y]])}
<h2>If things go worse</h2>{tb(["Supported earnings","Rate as entered","Rate +1 point","Rate +2 points"], [[("As shown" if s["earnings"]==0 else f"Down {-s['earnings']:.0%}")]+[x(v) for v in s["dsc"]] for s in res["stress"]])}
<h2>Findings</h2>{fl}<h2>Documents to collect</h2><div class=t>{tb(["Document","Why"], docs)}</div>
<p class=n>This is a preparation screen based on information supplied to us, which we did not audit. Rules: {e(res['rules'])}. It is not a loan approval, a business valuation, tax or legal advice, or the lender-ordered Quality of Earnings report. Lenders may set stricter standards. Confirm the final structure with your lender.</p>"""

def deliver(src, out, sample=False, pdf=True, checked=False):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); inp = read_intake(src); res = run_engine(inp)
    if not res["ok"]: raise SystemExit("Intake needs correction:\n- " + "\n- ".join(res["errors"]))
    docs = documents(inp, res); (out / "result.json").write_text(json.dumps(res, indent=1)); build(inp, res, docs, out / "screen.xlsx", sample)
    h = (out / "memo.html").resolve(); h.write_text(memo(inp, res, docs, sample, checked))
    if pdf: subprocess.run(["node", "-e", "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+process.argv[1]);await p.pdf({path:process.argv[2],preferCSSPageSize:true,printBackground:true});await b.close()})()", str(h), str(out / "memo.pdf")], check=True, timeout=60)
    return inp, res
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2: raise SystemExit(__doc__)
    _, r = deliver(a[0], a[1], "--sample" in sys.argv, checked="--documents-checked" in sys.argv); print(r["verdict"], {k: round(v["dsc"], 3) for k, v in r["cases"].items()})
