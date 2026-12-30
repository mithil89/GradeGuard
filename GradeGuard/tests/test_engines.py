"""Code 10: automatic tests. Run with:  python -m pytest"""
import pytest

import attendance_engine as att
import gpa_engine as gpa
import planner
import storage
from app import create_app
from models import Course, Semester


def test_college_example_sgpa_and_cgpa():
    s = storage.sample()
    assert gpa.sgpa(s.courses) == 9.5                       # 152 / 16
    assert round(gpa.cgpa(s.semesters, s.courses), 2) == 8.53   # 1229 / 144


def test_required_sgpa_cases():
    past = [Semester(1, "I", 40, 312)]
    now = [Course(2, "", "X", "TH", 40)]
    assert gpa.required_sgpa(past, now, 8.2)["needed"] == 8.6
    assert gpa.required_sgpa(past, now, 9.5)["status"] == "impossible"
    assert gpa.required_sgpa(past, now, 3.0)["status"] == "secured"
    assert gpa.required_sgpa(past, [], 8) is None


def test_grade_plan_reaches_goal():
    courses = storage.sample().courses
    plan = gpa.grade_plan(courses, 8.0)
    assert sum(c.credits * plan[c.id] for c in courses) >= 8.0 * 16


def test_attendance():
    assert att.can_miss(24, 30) == 2
    assert att.can_miss(21, 30) == 0
    assert att.must_attend(21, 30) == 6
    assert att.must_attend(30, 40) == 0        # exactly 75%
    assert att.must_attend(0, 0) == 0
    with pytest.raises(ValueError):
        att.can_miss(5, 4)


def test_final_exam():
    assert gpa.final_needed(48, 40, 70) == (55.0, "reachable")
    assert gpa.final_needed(30, 40, 90)[1] == "impossible"
    assert gpa.final_needed(45, 40, 40)[1] == "secured"
    assert gpa.final_needed(None, 40, 70) is None


def test_risk_and_skip_day():
    s = storage.sample()
    assert planner.risk(s.courses[1], s)[0] == "Critical"
    assert planner.risk(s.courses[0], s)[0] == "Watch"
    rows = planner.skip_day(s, 1)              # Tuesday
    assert rows[0]["below"] is True


def test_damaged_file_is_not_overwritten(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("{broken")
    with pytest.raises(storage.DataError):
        storage.load(path)
    assert path.read_text() == "{broken"


def test_website_end_to_end(tmp_path):
    path = tmp_path / "data.json"
    client = create_app(path).test_client()
    assert client.get("/").status_code == 200
    with client.session_transaction() as session:
        token = session["token"]
    post = lambda url, **data: client.post(url, data={"token": token, **data},
                                           follow_redirects=True)
    assert client.post("/setup/sample").status_code == 400     # no token
    post("/setup/sample")
    for url in ["/", "/subjects", "/subjects/11", "/simulator", "/planner?day=1",
                "/setup", "/export.csv"]:
        assert client.get(url).status_code == 200, url
    post("/subjects/11/mark/absent")
    assert storage.load(path).courses[0].total == 31
    reply = post("/subjects", name="Physics Lab", type="LAB", credits="1",
                 attended="3", total="4", final_weight="0", expected="9")
    assert b"Saved Physics Lab" in reply.data
    bad = post("/subjects", name="Bad", type="TH", credits="3",
               attended="5", total="4", final_weight="0", expected="9")
    assert bad.status_code == 400
    post("/setup/semester", name="Extra", credits="20", points="170")
    post("/setup/goals", target="8.5", limit="75", cut10="90", cut9="80",
         cut8="70", cut7="60", cut6="55", cut5="50", cut4="40")
    post("/simulator/save", grade11="10")
    assert storage.load(path).courses[0].expected == 10
    reply = client.post("/api/whatif", json={"grades": {"11": 10}},
                        headers={"X-Token": token})
    assert "sgpa" in reply.get_json()
    post("/subjects/11/delete")
    post("/setup/semester/1/delete")
    post("/setup/clear", confirm="yes")
    assert storage.load(path).courses == []
