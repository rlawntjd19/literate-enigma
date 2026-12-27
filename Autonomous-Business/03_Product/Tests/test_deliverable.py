import json, subprocess, sys, pathlib, copy, pytest
from openpyxl import load_workbook
SRC = pathlib.Path(__file__).parents[1] / "Source_Code"; sys.path.insert(0, str(SRC))
from intake import write_template, read_intake; from deliver import deliver, run_engine; from cashproof import summarise; from sample import SAMPLE

def variants():
    a = copy.deepcopy(SAMPLE); a["deal"].update(realEstateValue=600000, price=2050000, sellerNote={"amount": 150000, "standby": "none", "rate": .07, "termYears": 7, "interestOnly": False}, buyerCash=230000)
    b = copy.deepcopy(SAMPLE); b["deal"].update(type="buyout", minorityEquity=20000); b["addbacks"] = []
    c = copy.deepcopy(SAMPLE); c["deal"].update(type="expansion", buyerNaics="238220", targetNaics="238210", existingDebtService=40000)
    c["addbacks"].append({"name": "Insurance payout", "category": "one_time", "evidence": "C", "amounts": [0, -30000, -25000]})
    for y in c["years"]: y["buyerEbitda"] = 90000
    c["years"][-1].pop("ownerComp")
    v = copy.deepcopy(SAMPLE); v["deal"].update(veteranBuyer=True, loanDate="2027-03-01", minorityEquity=10000)
    return {"expansion_with_reductions": c, "veteran": v, "sample": SAMPLE, "realestate": a, "buyout_no_addbacks": b}

@pytest.mark.parametrize("name", list(variants()))
def test_workbook_formulas_match_engine(tmp_path, name):
    write_template(tmp_path / "in.xlsx", variants()[name]); inp, res = deliver(tmp_path / "in.xlsx", tmp_path / "o", pdf=False)
    subprocess.run(["soffice", f"-env:UserInstallation=file://{tmp_path}/lo", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(tmp_path / "calc"), str(tmp_path / "o/screen.xlsx")], check=True, capture_output=True, timeout=90)
    wb = load_workbook(tmp_path / "calc/screen.xlsx", data_only=True)
    assert not [c.coordinate for w in wb for r in w.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("#")]
    cov = {r[0]: r[1:4] for r in wb["Coverage"].iter_rows(values_only=True) if r[0]}
    assert cov["7(a) loan"][0] == pytest.approx(res["structure"]["loan"]); assert cov["7(a) term (years)"][0] == res["structure"]["term"]
    assert cov["Total debt service"][0] == pytest.approx(res["structure"]["totalDS"])
    for i, k in enumerate(("marketed", "documented", "strict")): assert cov["Coverage used (higher of the two)"][i] == pytest.approx(res["cases"][k]["dsc"], abs=1e-6)

def test_intake_round_trip(tmp_path):
    write_template(tmp_path / "t.xlsx", SAMPLE); assert run_engine(read_intake(tmp_path / "t.xlsx"))["cases"] == run_engine(SAMPLE)["cases"]
def test_blank_template_is_rejected(tmp_path):
    write_template(tmp_path / "t.xlsx")
    with pytest.raises(SystemExit): deliver(tmp_path / "t.xlsx", tmp_path / "o", pdf=False)
def test_text_in_number_cell_names_the_field(tmp_path):
    bad = copy.deepcopy(SAMPLE); bad["deal"]["price"] = "about 1.4m"; write_template(tmp_path / "t.xlsx", bad)
    with pytest.raises(ValueError, match="Total purchase price"): read_intake(tmp_path / "t.xlsx")
def test_client_text_is_escaped(tmp_path):
    x = copy.deepcopy(SAMPLE); x["deal"]["name"] = "<script>alert(1)</script>"; write_template(tmp_path / "t.xlsx", x); deliver(tmp_path / "t.xlsx", tmp_path / "o", pdf=False)
    assert "<script>" not in (tmp_path / "o/memo.html").read_text()
def test_cash_proof(tmp_path):
    p = tmp_path / "b.csv"; p.write_text('Date,Description,Amount\n01/05/2026,CARD DEPOSIT,"1,000.00"\n01/09/2026,Online transfer from savings,5000\n01/11/2026,RENT,-900\n2026-02-02,CHECK DEPOSIT,250.50\n')
    r = summarise([p]); assert r["months"] == {"2026-01": 1000.0, "2026-02": 250.5}; assert len(r["excluded"]) == 1
def test_cash_proof_credit_column_and_bad_file(tmp_path):
    p = tmp_path / "c.csv"; p.write_text("Posting Date,Details,Debit,Credit\n1/2/26,Deposit,,300\n1/3/26,Fee,12,\n"); assert summarise([p])["total"] == 300
    q = tmp_path / "d.csv"; q.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError): summarise([q])
def test_memo_says_who_checked_the_documents(tmp_path):
    write_template(tmp_path / "t.xlsx", SAMPLE); deliver(tmp_path / "t.xlsx", tmp_path / "a", pdf=False); deliver(tmp_path / "t.xlsx", tmp_path / "b", pdf=False, checked=True)
    assert "We did not review the documents" in (tmp_path / "a/memo.html").read_text(); assert "We did not review the documents" not in (tmp_path / "b/memo.html").read_text()
