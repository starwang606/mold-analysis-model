"""
模具试模问题分析系统 — Flask Application
"""

import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, abort

from data.problems import PROBLEMS, PROBLEM_BY_CODE
from logic.scoring import compute_score
from logic.analysis import build_root_cause_report
from config import CATEGORIES, DIMENSIONS, DIMENSION_COLORS, DIMENSION_ICONS

app = Flask(__name__)

# In-memory storage (resets on server restart)
ANALYSES: list = []


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _parse_problem_inputs(form) -> list:
    """Extract selected problems and their ratings from the POST form."""
    problems_in = []
    for p in PROBLEMS:
        code = p["code"]
        if form.get(f"sel_{code}"):  # checkbox checked
            problems_in.append({
                "code": code,
                "severity":  int(form.get(f"sev_{code}", 1)),
                "frequency": int(form.get(f"freq_{code}", 1)),
                "impact":    int(form.get(f"imp_{code}", 1)),
            })
    return problems_in


def _assemble_result(meta: dict, problem_inputs: list) -> dict:
    scoring = compute_score(problem_inputs)
    analysis = build_root_cause_report(problem_inputs)

    return {
        "id": len(ANALYSES) + 1,
        "trial_name": meta.get("trial_name", "未命名试模"),
        "mold_number": meta.get("mold_number", "—"),
        "material":    meta.get("material", "—"),
        "operator":    meta.get("operator", "—"),
        "date":        meta.get("date", str(datetime.date.today())),
        "created_at":  datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "problem_inputs": problem_inputs,
        **scoring,
        **analysis,
    }


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    recent = ANALYSES[-5:][::-1]
    return render_template("index.html", recent=recent)


@app.route("/trial/new")
def trial_new():
    # Group problems by category for the form
    grouped = {cat: [] for cat in CATEGORIES}
    for p in PROBLEMS:
        grouped[p["category"]].append(p)
    return render_template("trial_form.html",
                           grouped=grouped,
                           categories=CATEGORIES,
                           today=str(datetime.date.today()))


@app.route("/trial/analyze", methods=["POST"])
def trial_analyze():
    meta = {
        "trial_name": request.form.get("trial_name", "").strip() or "未命名试模",
        "mold_number": request.form.get("mold_number", "").strip() or "—",
        "material":    request.form.get("material", "").strip() or "—",
        "operator":    request.form.get("operator", "").strip() or "—",
        "date":        request.form.get("date", str(datetime.date.today())),
    }
    problem_inputs = _parse_problem_inputs(request.form)
    if not problem_inputs:
        grouped = {cat: [] for cat in CATEGORIES}
        for p in PROBLEMS:
            grouped[p["category"]].append(p)
        return render_template("trial_form.html",
                               grouped=grouped,
                               categories=CATEGORIES,
                               today=str(datetime.date.today()),
                               error="请至少选择一个问题后再提交分析。")

    result = _assemble_result(meta, problem_inputs)
    ANALYSES.append(result)
    return redirect(url_for("trial_result", id=result["id"]))


@app.route("/trial/result/<int:id>")
def trial_result(id):
    if id < 1 or id > len(ANALYSES):
        abort(404)
    result = ANALYSES[id - 1]
    return render_template("results.html",
                           r=result,
                           categories=CATEGORIES,
                           dimensions=DIMENSIONS,
                           dim_colors=DIMENSION_COLORS,
                           dim_icons=DIMENSION_ICONS)


@app.route("/history")
def history():
    return render_template("history.html", analyses=ANALYSES[::-1])


@app.route("/api/problem/<code>")
def api_problem(code):
    p = PROBLEM_BY_CODE.get(code)
    if not p:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "code": p["code"],
        "name": p["name"],
        "category": p["category"],
        "weight": p["weight"],
        "causes": p["causes"],
        "suggestions": p["suggestions"],
    })


@app.route("/api/preview", methods=["POST"])
def api_preview():
    """Quick score preview from form data (used by live JS estimate)."""
    data = request.get_json(force=True, silent=True) or {}
    problem_inputs = data.get("problems", [])
    if not problem_inputs:
        return jsonify({"score": 0, "grade_zh": "—", "grade_color": "#95a5a6"})
    result = compute_score(problem_inputs)
    return jsonify({
        "score": result["score"],
        "gauge_pct": result["gauge_pct"],
        "grade_zh": result["grade_zh"],
        "grade_color": result["grade_color"],
    })


# ─── Error handlers ───────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("base.html"), 404


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  模具试模问题分析系统")
    print("  访问地址: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, port=5000)
