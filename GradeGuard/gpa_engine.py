"""Code 3: SGPA, CGPA, target and final exam calculations."""
import math


def sgpa(courses, grades=None):
    """Grade points of the semester / credits of the semester."""
    grades = grades or {}
    credits = sum(c.credits for c in courses)
    if credits == 0:
        return None
    return sum(c.credits * grades.get(c.id, c.expected) for c in courses) / credits


def past_totals(semesters):
    return sum(s.credits for s in semesters), sum(s.points for s in semesters)


def cgpa(semesters, courses=(), grades=None):
    """All grade points / all credits. NOT an average of SGPAs."""
    credits, points = past_totals(semesters)
    current = sgpa(courses, grades)
    if current is not None:
        extra = sum(c.credits for c in courses)
        credits += extra
        points += current * extra
    return points / credits if credits else None


def required_sgpa(semesters, courses, target):
    """What this semester needs for the target CGPA. None if it cannot be asked."""
    current = sum(c.credits for c in courses)
    if target is None or current == 0:
        return None
    past_credits, past_points = past_totals(semesters)
    needed = (target * (past_credits + current) - past_points) / current
    best = (past_points + 10 * current) / (past_credits + current)
    if needed > 10 + 1e-9:
        status = "impossible"
    elif needed <= 0:
        status = "secured"
    elif needed <= 4:
        status = "pass"
    else:
        status = "reachable"
    # Round up, so the figure shown is never too low to reach the target.
    shown = math.ceil(round(needed * 100, 6)) / 100
    return {"needed": shown, "best_cgpa": best, "status": status}


def grade_plan(courses, needed):
    """One set of passing grades that reaches the needed SGPA.

    Start with D everywhere, then raise the lowest grade (biggest credits
    first) until there are enough grade points.
    """
    credits = sum(c.credits for c in courses)
    if credits == 0 or needed is None or needed > 10:
        return None
    steps = [4, 5, 6, 7, 8, 9, 10]
    level = {c.id: 0 for c in courses if c.credits > 0}
    goal = needed * credits
    while sum(c.credits * steps[level[c.id]] for c in courses if c.id in level) < goal - 1e-9:
        options = [c for c in courses if c.id in level and level[c.id] < 6]
        if not options:
            break
        pick = min(options, key=lambda c: (level[c.id], -c.credits))
        level[pick.id] += 1
    return {cid: steps[i] for cid, i in level.items()}


def final_needed(internal, weight_percent, target_total):
    """Percentage needed in the final paper.

    internal: marks already earned out of the course total of 100.
    Returns (value, status) with status secured / reachable / impossible.
    """
    if internal is None or weight_percent <= 0:
        return None
    needed = (target_total - internal) * 100 / weight_percent
    if needed <= 0:
        return 0.0, "secured"
    needed = math.ceil(round(needed * 10, 6)) / 10
    return needed, ("impossible" if needed > 100 else "reachable")
