import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "09_Operations/Automation"))
from daily import due
D = datetime.date
def row(**k): return {"company": "X", "stage": "Contacted", "sent_date": "2027-01-05", "last_contact": "2027-01-05", "reply": "", "do_not_contact": "no", **k}

def test_follow_ups_fall_on_the_documented_days(tmp_path):
    at = lambda d, **k: [t for t in due(d, [row(**k)], tmp_path) if t.startswith("X")]
    assert not at(D(2027, 1, 8)); assert "first follow-up" in at(D(2027, 1, 9))[0]
    assert not at(D(2027, 1, 12), last_contact="2027-01-09"); assert "last follow-up" in at(D(2027, 1, 16), last_contact="2027-01-09")[0]
    assert not at(D(2027, 2, 16), last_contact="2027-01-16")  # sequence finished
def test_nobody_who_replied_or_opted_out_is_chased(tmp_path):
    for k in ({"reply": "no thanks"}, {"do_not_contact": "yes"}, {"stage": "Closed lost"}, {"sent_date": ""}):
        assert not [t for t in due(D(2027, 1, 20), [row(**k)], tmp_path) if t.startswith("X")]
def test_deadlines_for_changing_course(tmp_path):
    assert any("Rewrite" in t for t in due(D(2027, 1, 26), [row()], tmp_path)); assert not any("Rewrite" in t for t in due(D(2027, 1, 25), [row()], tmp_path))
    assert any("fallback" in t for t in due(D(2027, 2, 19), [row()], tmp_path)); assert not any("fallback" in t for t in due(D(2027, 2, 19), [row(stage="Paid")], tmp_path))
def test_client_files_are_flagged_after_30_days(tmp_path):
    o = tmp_path / "1001"; (o / "out").mkdir(parents=True); (o / "intake.xlsx").write_text("x"); (o / "out/memo.pdf").write_text("x"); (o / "delivered.txt").write_text("2027-01-10")
    assert not due(D(2027, 2, 8), [], tmp_path); assert due(D(2027, 2, 9), [], tmp_path) == ["Order 1001: delete 1 client source files"]
    (o / "intake.xlsx").unlink(); assert not due(D(2027, 3, 9), [], tmp_path)
