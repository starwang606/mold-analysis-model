"""
Root cause analysis: aggregates 人机料法环 causes across reported problems,
weighted by severity × frequency × impact.
"""

from config import DIMENSIONS
from data.problems import PROBLEM_BY_CODE


def build_root_cause_report(problem_inputs: list, problem_db: dict = None) -> dict:
    """
    Returns:
        root_causes: {dim: [(cause_str, weight), ...]} sorted desc
        top_causes:  {dim: [top3 cause strings]}
        suggestions: deduplicated list of corrective suggestions
    """
    if problem_db is None:
        problem_db = PROBLEM_BY_CODE

    buckets = {dim: {} for dim in DIMENSIONS}
    all_suggestions = []

    for pi in problem_inputs:
        code = pi["code"]
        problem = problem_db.get(code)
        if not problem:
            continue

        weight = int(pi.get("severity", 1)) * int(pi.get("frequency", 1)) * int(pi.get("impact", 1))

        for dim in DIMENSIONS:
            causes = problem["causes"].get(dim, [])
            for cause in causes:
                buckets[dim][cause] = buckets[dim].get(cause, 0) + weight

        for s in problem.get("suggestions", []):
            if s not in all_suggestions:
                all_suggestions.append(s)

    # Sort each bucket by accumulated weight
    root_causes = {}
    top_causes = {}
    for dim in DIMENSIONS:
        sorted_causes = sorted(buckets[dim].items(), key=lambda x: -x[1])
        root_causes[dim] = sorted_causes  # list of (cause, weight)
        top_causes[dim] = [c for c, _ in sorted_causes[:3]]

    # Compute max weight across all dims for relative bar widths
    all_weights = [w for dim in DIMENSIONS for _, w in root_causes[dim]]
    max_weight = max(all_weights) if all_weights else 1

    # Add relative percent for display
    root_causes_display = {}
    for dim in DIMENSIONS:
        entries = []
        for cause, w in root_causes[dim]:
            entries.append({
                "cause": cause,
                "weight": w,
                "pct": round(w / max_weight * 100),
            })
        root_causes_display[dim] = entries

    return {
        "root_causes": root_causes_display,
        "top_causes": top_causes,
        "suggestions": all_suggestions,
    }
