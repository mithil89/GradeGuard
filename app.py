"""Code 1: the website. Run with:  python app.py"""
import secrets
from pathlib import Path

from flask import (Flask, Response, abort, flash, jsonify, redirect,
                   render_template, request, session, url_for)

import attendance_engine as att
import gpa_engine as gpa
import planner
import storage
from models import Course, Semester, Student, GRADES, POINTS, DAYS, grade_name

DATA = Path(__file__).parent / "data" / "data.json"


def number(name, label, low, high, whole=False, optional=False):
    raw = request.form.get(name, "").strip()
    if not raw:
        if optional:
            return None
        raise ValueError(f"Enter {label}.")
    try:
        value = int(raw) if whole else float(raw)
    except ValueError:
        raise ValueError(f"{label} must be a {'whole ' if whole else ''}number.")
    if not low <= value <= high:
        raise ValueError(f"{label} must be between {low} and {high}.")
    return value


def text(name, label, optional=False):
    value = request.form.get(name, "").strip()[:80]
    if not value and not optional:
        raise ValueError(f"Enter {label}.")
    return value


def create_app(data_file=DATA):
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(16)

    def load():
        return storage.load(data_file)

    def save(student):
        storage.save(student, data_file)

    def find(items, item_id):
        for item in items:
            if item.id == item_id:
                return item
        abort(404)

    def back(default="dashboard"):
        nxt = request.form.get("next", "")
        ok = nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt
        return redirect(nxt if ok else url_for(default))

    @app.before_request
    def protect_forms():
        session.setdefault("token", secrets.token_hex(16))
        if request.method == "POST":
            sent = request.form.get("token") or request.headers.get("X-Token")
            if sent != session["token"]:
                abort(400, "This page expired. Reload it and try again.")

    @app.context_processor
    def shared():
        return dict(att=att, gpa=gpa, GRADES=GRADES, DAYS=DAYS,
                    grade_name=grade_name, token=session.get("token"))

    @app.errorhandler(storage.DataError)
    def damaged(error):
        return Response(str(error), 500, mimetype="text/plain")

    @app.get("/")
    def dashboard():
        s = load()
        order = {"Critical": 0, "Watch": 1, "Safe": 2}
        rows = sorted(((c, *planner.risk(c, s)) for c in s.courses),
                      key=lambda r: order[r[1]])
        return render_template(
            "dashboard.html", s=s, rows=rows,
            sgpa=gpa.sgpa(s.courses), so_far=gpa.cgpa(s.semesters),
            projected=gpa.cgpa(s.semesters, s.courses),
            need=gpa.required_sgpa(s.semesters, s.courses, s.target))

    @app.route("/subjects", methods=["GET", "POST"])
    @app.route("/subjects/<int:cid>", methods=["GET", "POST"])
    def subjects(cid=None):
        s = load()
        course = find(s.courses, cid) if cid else None
        if request.method == "POST":
            try:
                total = number("total", "Classes held", 0, 1000, whole=True)
                attended = number("attended", "Classes attended", 0, 1000, whole=True)
                att.check_counts(attended, total)
                weight = number("final_weight", "Final exam weight", 0, 100)
                internal = number("internal", "Internal marks", 0, 100, optional=True)
                if internal is not None and internal + weight > 100:
                    raise ValueError("Internal marks plus final exam weight cannot exceed 100.")
                kind = request.form.get("type")
                expected = number("expected", "Expected grade", 0, 10, whole=True)
                if kind not in ("TH", "LAB") or expected not in POINTS:
                    raise ValueError("Choose a type and grade from the lists.")
                new = Course(
                    id=course.id if course else s.new_id(),
                    code=text("code", "Course code", optional=True),
                    name=text("name", "Course name"), type=kind,
                    credits=number("credits", "Credits", 0, 30),
                    attended=attended, total=total,
                    timetable=[number(f"day{i}", f"{d} classes", 0, 8, whole=True,
                                      optional=True) or 0 for i, d in enumerate(DAYS)],
                    internal=internal, final_weight=weight, expected=expected)
            except ValueError as error:
                flash(str(error))
                return render_template("subjects.html", s=s, course=course,
                                       form=request.form), 400
            if course:
                s.courses[s.courses.index(course)] = new
            else:
                s.courses.append(new)
            save(s)
            flash(f"Saved {new.name}.")
            return redirect(url_for("subjects"))
        form = {}
        if course:
            form = {k: ("" if v is None else v) for k, v in vars(course).items()}
            form.update({f"day{i}": n for i, n in enumerate(course.timetable)})
        return render_template("subjects.html", s=s, course=course, form=form)

    @app.post("/subjects/<int:cid>/mark/<any(present, absent):what>")
    def mark(cid, what):
        s = load()
        course = find(s.courses, cid)
        course.total += 1
        course.attended += what == "present"
        save(s)
        flash(f"Marked {what} for {course.name}.")
        return back()

    @app.post("/subjects/<int:cid>/delete")
    def delete_course(cid):
        s = load()
        s.courses.remove(find(s.courses, cid))
        save(s)
        flash("Course deleted.")
        return redirect(url_for("subjects"))

    @app.get("/simulator")
    def simulator():
        s = load()
        need = gpa.required_sgpa(s.semesters, s.courses, s.target)
        plan = None
        if need and need["status"] != "impossible":
            plan = gpa.grade_plan(s.courses, max(need["needed"], 0))
        return render_template("simulator.html", s=s, need=need, plan=plan,
                               sgpa=gpa.sgpa(s.courses),
                               cgpa=gpa.cgpa(s.semesters, s.courses))

    @app.post("/api/whatif")
    def whatif():
        s = load()
        data = request.get_json(silent=True)
        try:
            grades = {int(k): int(v) for k, v in data["grades"].items()}
            if any(v not in POINTS for v in grades.values()):
                raise ValueError
        except (TypeError, KeyError, ValueError, AttributeError):
            return jsonify(error="Invalid grades"), 400
        return jsonify(sgpa=gpa.sgpa(s.courses, grades),
                       cgpa=gpa.cgpa(s.semesters, s.courses, grades))

    @app.post("/simulator/save")
    def save_grades():
        s = load()
        for c in s.courses:
            value = request.form.get(f"grade{c.id}", type=int)
            if value in POINTS:
                c.expected = value
        save(s)
        flash("Expected grades saved.")
        return redirect(url_for("simulator"))

    @app.get("/planner")
    def skip_planner():
        s = load()
        day = request.args.get("day", 0, type=int)
        day = day if 0 <= day < 6 else 0
        return render_template("planner.html", s=s, day=day,
                               rows=planner.skip_day(s, day))

    @app.get("/setup")
    def setup():
        return render_template("setup.html", s=load())

    @app.post("/setup/goals")
    def goals():
        s = load()
        try:
            target = number("target", "Target CGPA", 0, 10, optional=True)
            limit = number("limit", "Attendance limit", 1, 99, whole=True)
            cutoffs = {p: number(f"cut{p}", f"Marks for {grade_name(p)}", 0, 100)
                       for p in POINTS if p}
            values = [cutoffs[p] for p in sorted(cutoffs)]
            if any(a >= b for a, b in zip(values, values[1:])):
                raise ValueError("A higher grade must need more marks than a lower one.")
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("setup"))
        s.target, s.limit, s.cutoffs = target, limit, cutoffs
        save(s)
        flash("Settings saved.")
        return redirect(url_for("setup"))

    @app.post("/setup/semester")
    def add_semester():
        s = load()
        try:
            name = text("name", "Semester name")
            credits = number("credits", "Credits", 0.5, 60)
            points = number("points", "Total grade points", 0, 600)
            if points > credits * 10:
                raise ValueError("Grade points cannot be more than credits x 10.")
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("setup"))
        s.semesters.append(Semester(s.new_id(), name, credits, points))
        save(s)
        flash(f"Added {name}.")
        return redirect(url_for("setup"))

    @app.post("/setup/semester/<int:sid>/delete")
    def delete_semester(sid):
        s = load()
        s.semesters.remove(find(s.semesters, sid))
        save(s)
        flash("Semester deleted.")
        return redirect(url_for("setup"))

    @app.post("/setup/sample")
    def load_sample():
        s = load()
        if s.courses or s.semesters:
            flash("Clear your data before loading the example.")
        else:
            save(storage.sample())
            flash("Example loaded. Attendance and marks in it are made up.")
        return redirect(url_for("dashboard"))

    @app.post("/setup/clear")
    def clear():
        if request.form.get("confirm") != "yes":
            flash("Tick the box to confirm, then press Clear all data.")
        else:
            save(Student())
            flash("All data cleared.")
        return redirect(url_for("setup"))

    @app.get("/export.csv")
    def export():
        return Response(storage.to_csv(load()), mimetype="text/csv", headers={
            "Content-Disposition": "attachment; filename=gradeguard.csv"})

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
