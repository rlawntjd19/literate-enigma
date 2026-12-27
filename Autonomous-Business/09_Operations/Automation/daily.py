"""Daily check: tests, SBA rule document and notices, private files in git, follow-ups due and files to delete.

Usage: python daily.py [--date YYYY-MM-DD]. Writes 12_Reporting/Daily/<date>.md. Exit 1 on failure.
"""
import csv, datetime, hashlib, json, pathlib, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[2]
STATE = ROOT / "09_Operations/Automation/rule_fingerprint.json"  # tracked, so it survives a fresh checkout
LISTING = "https://www.sba.gov/document/sop-50-10-lender-development-company-loan-programs/"
PRIVATE = ("00_Executive", "01_Research", "02_Strategy", "06_Sales", "08_Finance", "12_Reporting", "14_Experiments", "orders")


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=300)
    return p.returncode == 0, (p.stdout + p.stderr).strip().splitlines()


def tests():
    a, _ = run(["node", "--test", "03_Product/Tests/engine.test.mjs"])
    b, out = run([sys.executable, "-m", "pytest", "-q", "03_Product/Tests"])
    return a and b, f"engine {'pass' if a else 'FAIL'}; deliverables {'pass' if b else 'FAIL'} ({out[-1] if out else 'no output'})"


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        return r.read()


def rule_page():
    """Watch the rule file we cite and the SBA page that lists every SOP 50 10 version, so a new file is seen too."""
    cfg = json.loads((ROOT / "05_Website/Source_Code/config.json").read_text())
    try:
        page = fetch(LISTING).decode("utf-8", "replace")
        now = {"file": hashlib.sha256(fetch(cfg["sop"])).hexdigest(),
               "versions": sorted(set(re.findall(r"Effective: ([A-Z][a-z]+ \d{1,2}, \d{4})", page)))}
    except Exception as e:
        return False, f"could not fetch ({type(e).__name__})"
    if not now["versions"]:
        return False, "the SBA page layout changed; no versions found"
    old = json.loads(STATE.read_text()) if STATE.exists() else None
    if old is None:
        STATE.write_text(json.dumps(now, indent=1))
        return True, f"baseline saved; {len(now['versions'])} versions listed"
    # A difference stays a failure until someone reviews the rules and deletes the baseline file.
    new = sorted(set(now["versions"]) - set(old["versions"]))
    if new:
        return False, "NEW VERSION listed: " + "; ".join(new) + ". Pause sales and review"
    return (True, "file and version list unchanged") if now["file"] == old["file"] else (False, "FILE CHANGED: pause sales and review")


def notices():
    """A new SBA notice stays a failure until someone reads it and adds a line to sba_notices.json."""
    known = json.loads((ROOT / "09_Operations/Automation/sba_notices.json").read_text())
    try:
        with ThreadPoolExecutor() as ex:  # newest first, 30 a page
            pages = list(ex.map(lambda n: fetch(f"https://www.sba.gov/documents/?query-1-page={n}").decode("utf-8", "replace"), range(1, 7)))
    except Exception as e:
        return False, f"could not fetch ({type(e).__name__})"
    found = [set(re.findall(r'href="https://www\.sba\.gov/document/([^"/]+)/"', p)) for p in pages]
    if min(map(len, found)) < 20:
        return False, "the SBA document list changed layout"
    new = sorted(s for s in set().union(*found) - set(known) if re.match(r"(policy|procedural|information)-notice|technote", s))
    return not new, "no unread notices" if not new else "READ BEFORE DELIVERING: " + "; ".join(new)


def privacy():
    ok, files = run(["git", "ls-files", "."])
    bad = [f for f in files if f.startswith(PRIVATE)]
    return ok and not bad, "no private folders tracked" if not bad else "tracked: " + ", ".join(bad[:5])


def pipeline():
    p = ROOT / "06_Sales/CRM.csv"
    if not p.exists():
        return "CRM not available in this checkout"
    rows = list(csv.DictReader(p.open()))
    sent = sum(bool(r["sent_date"]) for r in rows)
    replies = sum(bool(r["reply"]) for r in rows)
    paid = sum(r["stage"] in ("Paid", "Delivered", "Monthly plan") for r in rows)
    return f"{len(rows)} firms, {sum(r['stage'] != 'Unqualified' for r in rows)} qualified or later, {sent} contacted, {replies} replied, {paid} paying"


def due(today, rows, orders):
    """What needs doing today: follow-ups by the documented sequence, test deadlines, and client files past 30 days."""
    day, out = datetime.date.fromisoformat, []
    sent = [day(r["sent_date"]) for r in rows if r["sent_date"]]
    for r in rows:
        if r["stage"] != "Contacted" or r["reply"] or r["do_not_contact"] == "yes" or not r["sent_date"]:
            continue
        first = day(r["sent_date"]); last = day(r["last_contact"] or r["sent_date"]); age = (today - first).days
        if last == first and age >= 4:
            out.append(f"{r['company']}: draft the first follow-up")
        elif last > first and age >= 11 and (last - first).days < 11:
            out.append(f"{r['company']}: draft the last follow-up" if (today - last).days >= 7 else f"{r['company']}: last follow-up on {last + datetime.timedelta(7)}")
    if sent:
        age = (today - min(sent)).days
        asked = sum(bool(r["reply"]) and r["stage"] in ("Sample sent", "Intake received", "Paid", "Delivered", "Monthly plan") for r in rows)
        paid = sum(r["stage"] in ("Paid", "Delivered", "Monthly plan") for r in rows)
        if age >= 21 and asked < 3:
            out.append(f"Day {age}: only {asked} asked for the sample. Rewrite the offer once")
        if age >= 45 and not paid:
            out.append(f"Day {age}: no paid report. Switch to the fallback service")
    for d in sorted(p for p in orders.glob("*") if p.is_dir()):
        mark = d / "delivered.txt"
        if mark.exists():
            left = [f for f in d.rglob("*") if f.is_file() and f != mark and d / "out" not in f.parents]
            if left and (today - day(mark.read_text().strip()[:10])).days >= 30:
                out.append(f"Order {d.name}: delete {len(left)} client source files")
    return out


if __name__ == "__main__":
    day = sys.argv[2] if sys.argv[1:2] == ["--date"] else datetime.datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
    checks = {"Tests": tests, "SBA rule document": rule_page, "SBA notices": notices, "Private files": privacy}
    with ThreadPoolExecutor() as ex:
        res = dict(zip(checks, ex.map(lambda f: f(), checks.values())))
    text = f"# Daily check {day}\n\n| Check | Result | Detail |\n|---|---|---|\n"
    text += "".join(f"| {k} | {'PASS' if ok else 'FAIL'} | {d} |\n" for k, (ok, d) in res.items())
    text += f"\nPipeline: {pipeline()}.\n"
    crm = ROOT / "06_Sales/CRM.csv"
    todo = due(datetime.date.fromisoformat(day), list(csv.DictReader(crm.open())) if crm.exists() else [], ROOT / "orders")
    text += "\nDue today: " + ("none.\n" if not todo else "\n" + "".join(f"- {t}\n" for t in todo))
    out = ROOT / f"12_Reporting/Daily/{day}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(text)
    sys.exit(0 if all(ok for ok, _ in res.values()) else 1)
