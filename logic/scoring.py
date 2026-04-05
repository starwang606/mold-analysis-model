"""
Scoring algorithm: maps reported problems to a 50%–300% score.
"""

from config import RAW_MIN, RAW_MAX, SCORE_MIN, SCORE_MAX, GRADES, CATEGORIES
from data.problems import PROBLEM_BY_CODE


def _normalize(raw: float) -> float:
    """Linear map from raw score to [SCORE_MIN, SCORE_MAX]."""
    clamped = max(RAW_MIN, min(raw, RAW_MAX))
    return SCORE_MIN + (clamped - RAW_MIN) / (RAW_MAX - RAW_MIN) * (SCORE_MAX - SCORE_MIN)


def get_grade(score: float):
    """Return (label_zh, label_en, color) for a given score."""
    for threshold, zh, en, color in GRADES:
        if score < threshold:
            return zh, en, color
    return GRADES[-1][1], GRADES[-1][2], GRADES[-1][3]


def compute_score(problem_inputs: list, problem_db: dict = None) -> dict:
    """
    Args:
        problem_inputs: list of dicts with keys:
            code, severity (1-5), frequency (1-5), impact (1-5)
        problem_db: optional override; defaults to PROBLEM_BY_CODE

    Returns dict with:
        score, grade_zh, grade_en, grade_color,
        category_scores, problem_details, raw_total
    """
    if problem_db is None:
        problem_db = PROBLEM_BY_CODE

    category_raws = {cat: 0.0 for cat in CATEGORIES}
    problem_details = []
    raw_total = 0.0

    for pi in problem_inputs:
        code = pi["code"]
        problem = problem_db.get(code)
        if not problem:
            continue

        sev = int(pi.get("severity", 1))
        freq = int(pi.get("frequency", 1))
        imp = int(pi.get("impact", 1))

        sub_raw = problem["weight"] * sev * freq * imp
        raw_total += sub_raw
        category_raws[problem["category"]] += sub_raw

        problem_details.append({
            "code": code,
            "name": problem["name"],
            "category": problem["category"],
            "weight": problem["weight"],
            "severity": sev,
            "frequency": freq,
            "impact": imp,
            "sub_raw": round(sub_raw, 2),
            "sub_score": round(_normalize(sub_raw), 1),
        })

    # Sort by sub_raw descending (worst first)
    problem_details.sort(key=lambda x: -x["sub_raw"])

    total_score = round(_normalize(raw_total), 1)
    grade_zh, grade_en, grade_color = get_grade(total_score)

    # Category scores (normalized independently)
    category_scores = {}
    for cat, raw in category_raws.items():
        if raw == 0:
            category_scores[cat] = {"score": 0.0, "pct": 0, "has_problems": False}
        else:
            sc = round(_normalize(raw), 1)
            # pct for bar: map score from 50-300 to 0-100%
            pct = round((sc - SCORE_MIN) / (SCORE_MAX - SCORE_MIN) * 100)
            category_scores[cat] = {"score": sc, "pct": pct, "has_problems": True}

    # Gauge percent for CSS conic-gradient: 0%=50, 100%=300
    gauge_pct = round((total_score - SCORE_MIN) / (SCORE_MAX - SCORE_MIN) * 100)

    return {
        "score": total_score,
        "grade_zh": grade_zh,
        "grade_en": grade_en,
        "grade_color": grade_color,
        "gauge_pct": gauge_pct,
        "raw_total": round(raw_total, 2),
        "category_scores": category_scores,
        "problem_details": problem_details,
    }
