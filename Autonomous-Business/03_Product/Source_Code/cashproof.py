"""Totals bank CSV exports into net deposits per month, leaving out transfers, loans and owner money."""
import csv, re, sys, json
from collections import defaultdict
from datetime import datetime
EXCLUDE = re.compile(r"\b(transfer|xfer|loan|line of credit|loc advance|owner contribution|capital contribution|refund|reversal|returned item|sba eidl)\b", re.I)
FMT = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y")

def _date(s):
    for f in FMT:
        try: return datetime.strptime(s.strip(), f)
        except ValueError: pass
    raise ValueError(f"Unrecognised date: {s}")
def _amt(s):
    s = (s or "").strip().replace("$", "").replace(",", "")
    if not s: return 0.0
    return -float(s[1:-1]) if s.startswith("(") and s.endswith(")") else float(s)

def summarise(paths):
    months, excluded, seen = defaultdict(float), [], 0
    for p in paths:
        with open(p, newline="", encoding="utf-8-sig") as f:
            rd = csv.DictReader(f); h = {k.lower().strip(): k for k in rd.fieldnames or []}
            dk = next((h[k] for k in ("date", "posting date", "transaction date", "posted date") if k in h), None)
            tk = next((h[k] for k in ("description", "memo", "details", "payee", "name") if k in h), None)
            ck = next((h[k] for k in ("credit", "deposits", "credits", "deposit") if k in h), None); ak = h.get("amount")
            if not dk or not (ck or ak): raise ValueError(f"{p}: need a date column and an amount or credit column")
            for r in rd:
                if not (r.get(dk) or "").strip(): continue
                a = abs(_amt(r[ck])) if ck else _amt(r[ak]); seen += 1
                if a <= 0: continue
                t = r.get(tk) or "" if tk else ""
                if EXCLUDE.search(t): excluded.append({"date": r[dk], "text": t, "amount": a}); continue
                months[_date(r[dk]).strftime("%Y-%m")] += a
    return {"rows": seen, "months": {k: round(v, 2) for k, v in sorted(months.items())}, "total": round(sum(months.values()), 2), "excluded": excluded}
if __name__ == "__main__": print(json.dumps(summarise(sys.argv[1:]), indent=1))
