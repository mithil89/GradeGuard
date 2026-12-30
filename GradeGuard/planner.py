"""Code 5: risk labels and the skip-a-day check."""
import attendance_engine as att
import gpa_engine as gpa


def risk(course, student):
    """Checked in order: Critical, then Watch, then Safe."""
    need = gpa.required_sgpa(student.semesters, student.courses, student.target)
    a, t, limit = course.attended, course.total, student.limit
    if att.is_below(a, t, limit):
        n = att.must_attend(a, t, limit)
        return "Critical", f"Below {limit}%. Attend the next {n} in a row."
    if need and need["status"] == "impossible":
        return "Critical", "Target CGPA cannot be reached this semester."
    if t and att.can_miss(a, t, limit) <= 2:
        return "Watch", f"Only {att.can_miss(a, t, limit)} safe misses left."
    if need and need["needed"] > 9:
        return "Watch", f"Target needs SGPA {need['needed']:.2f}."
    if t == 0:
        return "Safe", "No classes recorded yet."
    return "Safe", f"You can miss {att.can_miss(a, t, limit)}."


def skip_day(student, day):
    """Effect of missing every class on one weekday (0 = Monday)."""
    rows = []
    for c in student.courses:
        n = c.timetable[day]
        if not n:
            continue
        after_total = c.total + n
        rows.append({
            "course": c, "classes": n,
            "before": att.percent(c.attended, c.total),
            "after": att.percent(c.attended, after_total),
            "below": att.is_below(c.attended, after_total, student.limit),
        })
    return rows
