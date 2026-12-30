"""Code 2: data shapes and the college grade table."""
from dataclasses import dataclass, field, asdict

# (points, new pattern, old pattern)
GRADES = [(10, "A+", "AA"), (9, "A", "AB"), (8, "B+", "BB"), (7, "B", "BC"),
          (6, "C+", "CC"), (5, "C", "CD"), (4, "D", "DD"), (0, "F", "FF")]
POINTS = [g[0] for g in GRADES]
PASS_POINTS = 4          # D is the minimum passing grade
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
# Estimated minimum marks (out of 100) for each grade. The college did not
# publish these, so they can be edited on the Setup page.
DEFAULT_CUTOFFS = {10: 90, 9: 80, 8: 70, 7: 60, 6: 55, 5: 50, 4: 40}


def grade_name(points):
    for p, new, old in GRADES:
        if p == points:
            return f"{new} / {old}"
    return str(points)


@dataclass
class Semester:
    id: int
    name: str
    credits: float
    points: float


@dataclass
class Course:
    id: int
    code: str
    name: str
    type: str                      # "TH" or "LAB"
    credits: float
    attended: int = 0
    total: int = 0
    timetable: list = field(default_factory=lambda: [0] * 6)   # classes Mon..Sat
    internal: float | None = None  # marks already earned out of the course's 100
    final_weight: float = 0        # final exam share, in percent
    expected: int = 8              # expected grade points


@dataclass
class Student:
    limit: int = 75
    target: float | None = None
    cutoffs: dict = field(default_factory=lambda: dict(DEFAULT_CUTOFFS))
    semesters: list = field(default_factory=list)
    courses: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            limit=int(d["limit"]),
            target=None if d["target"] is None else float(d["target"]),
            cutoffs={int(k): float(v) for k, v in d["cutoffs"].items()},
            semesters=[Semester(**s) for s in d["semesters"]],
            courses=[Course(**c) for c in d["courses"]],
        )

    def new_id(self):
        ids = [x.id for x in self.semesters + self.courses]
        return max(ids, default=0) + 1
