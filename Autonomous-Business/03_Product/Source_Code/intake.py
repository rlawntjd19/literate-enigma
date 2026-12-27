"""Intake workbook: writes the blank template and reads a completed one into engine input."""
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

DEAL = [  # key, label, kind, help
 ("name", "Deal name", "text", "Use a code name if the listing is confidential"),
 ("industry", "Industry", "text", ""),
 ("type", "Transaction type", "type", "initial / expansion / buyout / esop"),
 ("price", "Total purchase price ($)", "num", "Including any real estate"),
 ("realEstateValue", "Real estate in the price ($)", "num", "Appraised or estimated value; 0 if none"),
 ("workingCapital", "Working capital financed ($)", "num", ""),
 ("closingCosts", "Closing costs and fees ($)", "num", "Include the SBA guaranty fee: for loans over $700,000 through September 2027, 3.5% of the guaranteed part up to $1 million, then 3.75%"),
 ("rate", "Expected interest rate", "pct", "Enter 10.25%"),
 ("buyerCash", "Buyer cash injection ($)", "num", "Leave blank to test at the minimum"),
 ("veteranBuyer", "Veterans will own at least 50% after closing", "yn", "Lets standby notes and minority investors supply the whole injection"),
 ("loanDate", "Expected SBA loan approval date", "text", "YYYY-MM-DD; only needed for veteran buyers"),
 ("minorityEquity", "Non-controlling minority equity ($)", "num", ""),
 ("existingDebtService", "Other yearly debt service that stays ($)", "num", ""),
 ("valuation", "Independent valuation ($)", "num", "Leave blank if none yet"),
 ("note.amount", "Seller note ($)", "num", ""),
 ("note.standby", "Seller note standby", "standby", "full = no payments for the life of the 7(a) loan"),
 ("note.rate", "Seller note rate", "pct", ""),
 ("note.termYears", "Seller note term (years)", "num", ""),
 ("note.interestOnly", "Seller note interest-only", "yn", ""),
 ("earnout", "Any earnout", "yn", ""),
 ("sellerStays", "Seller stays as employee, officer or owner", "yn", ""),
 ("consultingMonths", "Seller consulting period (months)", "num", ""),
 ("specialPurpose", "Special purpose property", "yn", ""),
 ("buyerNaics", "Buyer NAICS (expansion only)", "text", ""),
 ("targetNaics", "Target NAICS (expansion only)", "text", ""),
 ("buyerOperatingYears", "Buyer full fiscal years in operation (expansion only)", "num", ""),
 ("newOwnerMonths", "Months the incoming owner has worked there (buyout only)", "num", "Enter 24 or more for an existing owner"),
 ("newOwnerControls", "Incoming owner will hold 50% or more, or the largest share (buyout only)", "yn", ""),
 ("top.replacementSalary", "Salary for the new owner ($/yr)", "num", "What the buyer needs to be paid"),
 ("top.ttmRevenue", "Trailing 12-month revenue ($)", "num", ""),
 ("buyer.personalObligations", "Buyer household obligations ($/yr)", "num", "Optional; enables the global test"),
 ("buyer.otherIncome", "Buyer household other income ($/yr)", "num", ""),
]
YEARS = [("revenue","Revenue, per tax return"),("netIncome","Net income, per tax return"),("interest","Interest expense"),("taxes","Income taxes"),
 ("depreciation","Depreciation (incl. Section 179)"),("amortization","Amortization"),("ownerComp","Seller compensation incl. payroll tax (0 if none)"),
 ("rentToSeller","Rent paid on real estate being bought"),("booksRevenue","Revenue, per books (P&L)"),("deposits","Net bank deposits"),("buyerEbitda","Buyer's own EBITDA (expansion only)")]
CATS = ["personal","one_time","related_party","unreported_cash","other"]
BOLD, FILL = Font(bold=True), PatternFill("solid", fgColor="FFF3C4")

def write_template(path, data=None):
    data = data or {}; d = data.get("deal", {}); wb = Workbook()
    ws = wb.active; ws.title = "Deal"; ws.append(["Field", "Your entry", "Notes"])
    dv = {"type": DataValidation(type="list", formula1='"initial,expansion,buyout,esop"'), "yn": DataValidation(type="list", formula1='"yes,no"'), "standby": DataValidation(type="list", formula1='"full,none"')}
    for v in dv.values(): ws.add_data_validation(v)
    for key, label, kind, hlp in DEAL:
        grp, _, k = key.rpartition(".")
        val = {"": d, "note": d.get("sellerNote", {}), "top": data, "buyer": data.get("buyer", {})}[grp].get(k)
        ws.append([label, ("yes" if val else "no") if kind == "yn" and val is not None else val, hlp])
        c = ws.cell(ws.max_row, 2); c.fill = FILL
        c.number_format = {"num": "#,##0", "pct": "0.00%"}.get(kind, "General")
        if kind in dv: dv[kind].add(c)
    ws2 = wb.create_sheet("Years"); ys = data.get("years", [{"label": f"FY{i}"} for i in ("-2", "-1", " last")])
    ws2.append(["Oldest year first"] + [y["label"] for y in ys])
    for k, label in YEARS:
        ws2.append([label] + [y.get(k) for y in ys])
        for c in ws2[ws2.max_row][1:]: c.fill, c.number_format = FILL, "#,##0"
    ws3 = wb.create_sheet("AddBacks"); ws3.append(["Item", "Category", "Evidence (A/B/C)"] + [y["label"] for y in ys] + ["Document"])
    for a in data.get("addbacks", [{} for _ in range(12)]):
        ws3.append([a.get("name"), a.get("category"), a.get("evidence")] + list(a.get("amounts", [None] * len(ys))) + [a.get("document")])
        for c in ws3[ws3.max_row]: c.fill = FILL
        for c in ws3[ws3.max_row][3:-1]: c.number_format = "#,##0"
    v1 = DataValidation(type="list", formula1=f'"{",".join(CATS)}"'); v2 = DataValidation(type="list", formula1='"A,B,C"')
    ws3.add_data_validation(v1); ws3.add_data_validation(v2); v1.add("B2:B60"); v2.add("C2:C60")
    ws4 = wb.create_sheet("Help")
    for r in ["Evidence A: ties to a tax return line and an invoice, statement, contract or payroll record.", "Evidence B: some support, but not both of the above.", "Evidence C: seller statement only.", "Enter anything that lowers earnings, such as non-recurring income, as a negative amount. It counts in every case.",
              "Do not send Social Security numbers, bank logins or customer names. Mask account numbers to the last four digits.", "Net bank deposits: total deposits less transfers between own accounts, loan proceeds, owner contributions and refunds."]: ws4.append([r])
    for w in wb:
        for c in w[1]: c.font = BOLD
        w.column_dimensions["A"].width = 52
        for col in "BCDEFGH": w.column_dimensions[col].width = 20
        w.freeze_panes = "B2" if w.title != "Help" else None
    if "Help" in wb.sheetnames: wb["Help"]["A1"].font = Font(bold=False); wb["Help"].column_dimensions["A"].width = 120
    wb.save(path)

def _num(v, where):
    if v is None or v == "": return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        try: return float(str(v).replace("$", "").replace(",", "").strip())
        except ValueError: raise ValueError(f"{where}: '{v}' is not a number")
    return v

def read_intake(path):
    wb = load_workbook(path, data_only=True)
    for s in ("Deal", "Years", "AddBacks"):
        if s not in wb.sheetnames: raise ValueError(f"Missing sheet: {s}")
    rows = {r[0]: r[1] for r in wb["Deal"].iter_rows(min_row=2, max_col=2, values_only=True) if r[0]}
    out = {"deal": {"sellerNote": {}}, "buyer": {}}
    for key, label, kind, _ in DEAL:
        v = rows.get(label)
        if v is None or v == "": continue
        v = _num(v, label) if kind in ("num", "pct") else (str(v).strip().lower() in ("yes", "true", "1", "y") if kind == "yn" else str(v).strip())
        grp, _, k = key.rpartition("."); {"": out["deal"], "note": out["deal"]["sellerNote"], "top": out, "buyer": out["buyer"]}[grp][k] = v
    ws = wb["Years"]; heads = [c.value for c in ws[1]][1:]; body = {r[0]: r[1:] for r in ws.iter_rows(min_row=2, values_only=True) if r[0]}
    cols = [i for i, h in enumerate(heads) if h and any(i < len(v) and v[i] is not None for v in body.values())]
    out["years"] = []
    for i in cols:
        y = {"label": str(heads[i]).strip()}
        for k, label in YEARS:
            v = _num(body.get(label, [None] * (i + 1))[i], f"{heads[i]} {label}")
            if v is not None: y[k] = v
        out["years"].append(y)
    out["addbacks"] = []
    for r in wb["AddBacks"].iter_rows(min_row=2, values_only=True):
        if not r[0]: continue
        out["addbacks"].append({"name": str(r[0]), "category": r[1] or "other", "evidence": str(r[2] or "C").strip().upper(),
            "amounts": [_num(r[3 + i], f"{r[0]}") or 0 for i in cols], "document": r[3 + len(heads)] if len(r) > 3 + len(heads) else None})
    return out
