"""Code 6: load and save data.json, and CSV export."""
import csv
import io
import json
import os
from pathlib import Path

from models import Student, Course, Semester, grade_name


class DataError(Exception):
    pass


def load(path):
    path = Path(path)
    if not path.exists():
        return Student()
    try:
        return Student.from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise DataError(f"{path} is damaged and was left untouched: {exc}")


def save(student, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(student.to_dict(), indent=2), encoding="utf-8")
    os.replace(temp, path)       # a crash cannot leave half a file


def _safe(text):
    """Stop spreadsheet programs from running text as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def to_csv(student):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Code", "Course", "Type", "Credits", "Attended", "Held", "Expected grade"])
    for c in student.courses:
        w.writerow([_safe(c.code), _safe(c.name), c.type, c.credits,
                    c.attended, c.total, grade_name(c.expected)])
    w.writerow([])
    w.writerow(["Past semester", "Credits", "Grade points"])
    for s in student.semesters:
        w.writerow([_safe(s.name), s.credits, s.points])
    return out.getvalue()


def sample():
    """Figures from the college example. Attendance and marks are made up."""
    past = [("Sem I", 21, 163), ("Sem II", 23, 176), ("Sem III", 22, 182),
            ("Sem IV", 22, 192), ("Sem V", 20, 180), ("Sem VI", 20, 184)]
    s = Student(target=8.55)
    s.semesters = [Semester(i + 1, n, c, p) for i, (n, c, p) in enumerate(past)]
    s.courses = [
        Course(11, "CH4203", "Plant Engineering and Project Economics", "TH", 2,
               24, 30, [1, 0, 1, 0, 0, 0], 48, 40, 9),
        Course(12, "MD4202", "Project Management", "TH", 2,
               21, 30, [0, 1, 0, 1, 0, 0], 45, 40, 9),
        Course(13, "CH4205", "Transport Phenomena", "TH", 2,
               29, 32, [1, 0, 0, 1, 0, 0], 52, 40, 8),
        Course(14, "CH4289", "Major Project", "LAB", 10,
               18, 20, [0, 0, 0, 0, 2, 0], None, 0, 10),
    ]
    return s
