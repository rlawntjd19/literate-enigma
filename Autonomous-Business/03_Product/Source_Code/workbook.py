"""Client workbook. Every total is a live formula, so a lender or CPA can trace and change it."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
YEL, HEAD, BLUE = PatternFill("solid", fgColor="F6BE1A"), Font(bold=True), Font(color="0000FF")
M, X, P = '#,##0;(#,##0);"-"', '0.00"x"', '0.00%'

def build(inp, res, docs, path, sample=False):
    d, note, ys, S = inp["deal"], inp["deal"].get("sellerNote", {}), inp["years"], res["structure"]
    wb = Workbook(); ny = len(ys)
    s0 = wb.active; s0.title = "Summary"
    I = wb.create_sheet("Inputs"); ref = {}
    def put(k, label, v, fmt=M):
        I.append([label, v]); r = I.max_row; c = I.cell(r, 2); c.number_format = fmt; c.font = BLUE; ref[k] = f"Inputs!$B${r}"
    I.append(["Input", "Value"])
    put("price", "Total purchase price", d["price"]); put("re", "Real estate in price", d.get("realEstateValue") or 0); put("wc", "Working capital", d.get("workingCapital") or 0)
    put("cc", "Closing costs", d.get("closingCosts") or 0); put("rate", "7(a) interest rate", d["rate"], P); put("reterm", "Real estate term (years)", min(d.get("realEstateTermYears") or 25, 25), "0")
    put("eq", "Minimum equity %", 0 if d["type"] == "esop" else 0.10, P); put("lim", "Share of equity that standby notes and minority investors can supply", res["structure"]["limitedShare"], P); put("min", "Minimum DSC", res["min"], X); put("note", "Seller note", note.get("amount") or 0)
    put("sb", "Seller note on full standby (1 = yes)", 1 if note.get("standby") == "full" else 0, "0"); put("nr", "Seller note rate", note.get("rate") or 0, P)
    nt = note.get("termYears") or 10; put("nt", "Seller note amortization used (years)", min(nt, 10) if note.get("interestOnly") else nt, "0")
    put("mi", "Minority equity", d.get("minorityEquity") or 0); put("ex", "Other yearly debt service", d.get("existingDebtService") or 0); put("rep", "Salary for the new owner", inp.get("replacementSalary") or 0)
    put("cash", "Buyer cash (blank = minimum)", d.get("buyerCash"))
    A = wb.create_sheet("Add-backs"); A.append(["Item", "Category", "Evidence", "In supported case", "In strict case"] + [y["label"] for y in ys] + ["Why excluded"])
    for a in res["earnings"]["addbacks"]:
        A.append([a["name"], a["category"], a["evidence"], int(a["documented"]), int(a["strict"])] + a["amounts"] + [a["reason"]])
        for c in A[A.max_row][5:5 + ny]: c.number_format, c.font = M, BLUE
    last = max(A.max_row, 2)
    E = wb.create_sheet("Earnings"); E.append(["Per tax return"] + [y["label"] for y in ys]); rows = {}
    for k, lab in [("revenue","Revenue"),("netIncome","Net income"),("interest","Interest"),("taxes","Income taxes"),("depreciation","Depreciation"),("amortization","Amortization"),("ownerComp","Seller compensation"),("rentToSeller","Rent on real estate being bought"),("buyerEbitda","Buyer's own EBITDA")]:
        E.append([lab] + [y.get(k, 0) for y in ys]); rows[k] = E.max_row
        for c in E[E.max_row][1:]: c.number_format, c.font = M, BLUE
    def line(k, lab, f, bold=False):
        E.append([lab] + [f(L(i + 2), i, ys[i]) for i in range(ny)]); rows[k] = E.max_row
        for c in E[E.max_row]: c.number_format = M; c.font = Font(bold=bold)
    line("ebitda", "Reported EBITDA", lambda c, i, y: f"=SUM({c}{rows['netIncome']}:{c}{rows['amortization']})", True)
    line("comp", "Owner compensation adjustment", lambda c, i, y: f"={c}{rows['ownerComp']}-{ref['rep']}")
    line("rent", "Rent add-back (real estate deals only)", lambda c, i, y: f"=IF({ref['re']}>0,{c}{rows['rentToSeller']},0)")
    line("buyer", "Buyer's own EBITDA (qualifying expansions only)", lambda c, i, y: f"={c}{rows['buyerEbitda']}" if res["creditType"] == "expansion" else 0)
    keep = lambda f, a: f"=SUMPRODUCT({f},{a})+SUMPRODUCT((1-{f})*({a}<0)*{a})"  # reductions always count
    ac = lambda i: L(6 + i); rng = lambda c: f"'Add-backs'!${c}$2:${c}${last}"
    line("am", "Add-backs, as marketed", lambda c, i, y: f"=SUM({rng(ac(i))})"); line("ad", "Add-backs, supported", lambda c, i, y: keep(rng('D'), rng(ac(i)))); line("as", "Add-backs, strict", lambda c, i, y: keep(rng('E'), rng(ac(i))))
    for k, lab, a in [("marketed","Adjusted EBITDA, as marketed","am"),("documented","Adjusted EBITDA, supported","ad"),("strict","Adjusted EBITDA, strict","as")]:
        line(k, lab, lambda c, i, y, a=a: f"={c}{rows['ebitda']}+{c}{rows['comp']}+{c}{rows['rent']}+{c}{rows['buyer']}+{c}{rows[a]}", True)
    C = wb.create_sheet("Coverage"); C.append(["Structure", "Amount"]); cr = {}
    def cl(k, lab, f, fmt=M): C.append([lab, f]); cr[k] = f"$B${C.max_row}"; C.cell(C.max_row, 2).number_format = fmt
    cl("uses", "Total project cost", f"={ref['price']}+{ref['wc']}+{ref['cc']}"); cl("bpp", "Business Purchase Price (excl. real estate)", f"={ref['price']}-{ref['re']}")
    cl("req", "Required equity injection", f"={ref['eq']}*" + (ref["price"] if res["creditType"] == "buyout" else cr["uses"]))
    cl("lim", "Counted from standby note and minority equity (up to the limit)", f"=MIN({ref['sb']}*{ref['note']}+{ref['mi']},{cr['req']}*{ref['lim']})"); cl("need", "Buyer cash needed", f"={cr['req']}-{cr['lim']}")
    cl("cash", "Buyer cash used", f"=IF(ISBLANK({ref['cash']}),{cr['need']},{ref['cash']})"); cl("loan", "7(a) loan", f"=MAX(0,{cr['uses']}-{cr['cash']}-{ref['note']}-{ref['mi']})")
    cl("term", "7(a) term (years)", f"=IF({ref['re']}>0,ROUND(({ref['re']}*{ref['reterm']}+({cr['uses']}-{ref['re']})*10)/{cr['uses']},0),10)", "0")
    cl("ds1", "7(a) debt service, yearly", f"=-PMT({ref['rate']}/12,{cr['term']}*12,{cr['loan']})*12")
    cl("ds2", "Seller note debt service, yearly", f"=IF(OR({ref['sb']}=1,{ref['note']}=0),0,IF({ref['nr']}=0,{ref['note']}/{ref['nt']},-PMT({ref['nr']}/12,{ref['nt']}*12,{ref['note']})*12))")
    cl("ds", "Total debt service", f"={cr['ds1']}+{cr['ds2']}+{ref['ex']}"); C.append([])
    C.append(["Coverage", "As marketed", "Supported", "Strict"]); hr = C.max_row; k3 = ["marketed", "documented", "strict"]; lc, pc = L(ny + 1), L(ny) if ny > 1 else None
    C.append(["Last fiscal year"] + [f"=Earnings!{lc}{rows[k]}/{cr['ds']}" for k in k3])
    C.append(["Two-year average"] + [f"=AVERAGE(Earnings!{pc}{rows[k]}:{lc}{rows[k]})/{cr['ds']}" if pc else "n/a" for k in k3])
    C.append(["Coverage used (higher of the two)"] + [f"=MAX({c}{hr+1}:{c}{hr+2})" for c in "BCD"]); C.append(["Minimum"] + [f"={ref['min']}"] * 3)
    for r in range(hr + 1, hr + 5):
        for c in C[r][1:4]: c.number_format = X
    C.append(["Meets the minimum"] + [f'=IF({c}{hr+3}>={c}{hr+4},"Yes","No")' for c in "BCD"])
    C.append(["Highest price that still pencils (solved, not live)"] + [res["cases"][k]["maxPrice"] for k in k3]); C.append(["Extra equity to reach the minimum at this price (solved, not live)"] + [round(res["cases"][k]["equityGap"]) for k in k3])
    for r in (C.max_row, C.max_row - 1):
        for c in C[r][1:4]: c.number_format = M
    F = wb.create_sheet("Findings"); F.append(["Level", "Finding", "Detail", "Source"]); [F.append([f["level"], f["title"], f["detail"], f["cite"]]) for f in res["flags"]]
    D = wb.create_sheet("Document list"); D.append(["Document", "Why it is needed", "Received"]); [D.append([a, b, ""]) for a, b in docs]
    title = ("SAMPLE, FICTIONAL DEAL: " if sample else "") + str(d.get("name", "Deal")); s0.append([title]); s0["A1"].font = Font(bold=True, size=14); s0.append([])
    s0.append(["", "As marketed", "Supported", "Strict"])
    for lab, r, f in [("Debt service coverage", hr+3, X), ("Minimum", hr+4, X), ("Meets the minimum", hr+5, "General"), ("Highest price that still pencils (solved, not live)", hr+6, M)]:
        s0.append([lab] + [f"=Coverage!{c}{r}" for c in "BCD"]); [setattr(c, "number_format", f) for c in s0[s0.max_row][1:4]]
    s0.append([]); s0.append(["Rules", res["rules"]]); s0.append(["Status", "Preparation screen. Not a loan approval, valuation, audit, or lender Quality of Earnings report."])
    for w in wb:
        w.sheet_view.showGridLines = False
        for c in w[3 if w.title == "Summary" else 1]: c.font, c.fill = HEAD, YEL
        w.column_dimensions["A"].width = 58 if w.title in ("Coverage", "Inputs", "Earnings", "Summary") else 34
        for i in range(2, 10): w.column_dimensions[L(i)].width = 18
    for w, cs in ((F, "BCD"), (D, "AB")):
        for c in cs: w.column_dimensions[c].width = 60
        for r in w.iter_rows():
            for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
    F.column_dimensions["A"].width = 12; A.column_dimensions[L(6 + ny)].width = 60; wb.save(path)
