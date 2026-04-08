# CLAUDE.md — Mold Trial Analysis System (模具试模问题分析系统)

## Project Overview

A self-contained Flask web application for injection mold trial quality assessment. It allows operators to select observed defects, rate them by severity/frequency/impact, and receive a computed quality score plus a root-cause analysis report structured around the 5-dimension 人机料法环 framework.

**Language note:** The domain is Chinese manufacturing. Problem definitions, UI labels, and comments are in Simplified Chinese. AI assistants should preserve this convention when adding or editing domain content.

---

## Architecture

```
app.py              ← Flask app: routes, in-memory storage, request parsing
config.py           ← All numeric constants and grade thresholds
data/
  problems.py       ← 30 defect definitions with root-cause mappings
logic/
  scoring.py        ← Score computation and grade lookup
  analysis.py       ← 人机料法环 root-cause aggregation
static/
  css/style.css     ← Plain CSS with CSS custom properties
  js/form.js        ← Vanilla JS for live score preview (300ms debounce)
templates/
  base.html         ← Shared layout
  index.html        ← Homepage; shows recent analyses
  trial_form.html   ← New analysis form
  results.html      ← Analysis report
  history.html      ← All past analyses
```

### Data flow

1. User submits `POST /trial/analyze` with form fields.
2. `_parse_problem_inputs()` extracts checked problems and their 1–5 ratings.
3. `compute_score()` calculates raw score (`weight × severity × frequency × impact` per problem), normalizes it to [50 %–300 %], and returns category breakdowns.
4. `build_root_cause_report()` aggregates dimension-level causes weighted by the same triple product.
5. `_assemble_result()` merges metadata + scoring + analysis into a single dict stored in the global `ANALYSES` list.
6. Response redirects to `GET /trial/result/<id>`.

---

## Running the Application

```bash
pip install -r requirements.txt   # only dependency: flask>=3.0.0
python app.py                     # starts on http://localhost:5000
```

No database setup required. All data lives in memory and resets on restart.

---

## Key Conventions

### Python

- **Snake_case** for all identifiers.
- No type hints in the current codebase; do not add them unless the file is being substantially refactored.
- Do not add docstrings or inline comments to code you did not change.
- Section dividers use the Unicode border style already present: `# ── Section Name ──────`.
- Constants live in `config.py`; do not hardcode numbers in `app.py` or the logic layer.

### Scoring constants (`config.py`)

| Constant | Value | Purpose |
|---|---|---|
| `RAW_MIN` | 0.1 | Lower normalization bound |
| `RAW_MAX` | 3750.0 | Upper normalization bound |
| `SCORE_MIN` | 50 | Best possible output score (%) |
| `SCORE_MAX` | 300 | Worst possible output score (%) |

Grade thresholds (score as % of baseline):

| Label | Range |
|---|---|
| 优秀 (Excellent) | < 80 % |
| 良好 (Good) | 80 %–120 % |
| 一般 (Average) | 120 %–160 % |
| 较差 (Poor) | 160 %–200 % |
| 严重 (Critical) | > 200 % |

### Problem definitions (`data/problems.py`)

Each problem dict has:
```python
{
    "code":        "APR_001",          # Prefix = category abbreviation, suffix = 3-digit number
    "name":        "缩水",              # Chinese name
    "category":    "appearance",       # Must match PROBLEM_CATEGORIES in config.py
    "weight":      0.8,                # Float in [0.3, 1.0]; reflects defect severity class
    "causes": {
        "人": ["..."],                 # One or more causal strings per dimension
        "机": [],
        "料": ["..."],
        "法": ["..."],
        "环": [],
    },
    "suggestions": ["..."],            # Actionable Chinese-language recommendations
}
```

All five dimension keys (`人`, `机`, `料`, `法`, `环`) must be present even if the list is empty.

### In-memory storage

`ANALYSES` is a module-level list in `app.py`. Each entry is a flat dict; the ID is the list index. There is **no persistence** — do not add persistence without also adding migration logic and updating the run instructions above.

### Frontend

- Vanilla JS only; do not introduce npm, bundlers, or JS frameworks.
- `form.js` calls `POST /api/preview` with a 300 ms debounce on any form change to update the live score gauge.
- CSS uses custom properties defined on `:root`; add new colours there, not inline.

---

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Homepage |
| GET | `/trial/new` | New analysis form |
| POST | `/trial/analyze` | Submit and process analysis |
| GET | `/trial/result/<id>` | View analysis report |
| GET | `/history` | All past analyses |
| GET | `/api/problem/<code>` | JSON: problem metadata |
| POST | `/api/preview` | JSON: live score preview |

**`POST /api/preview` request body:**
```json
{
  "problems": [
    {"code": "APR_001", "severity": 3, "frequency": 2, "impact": 4}
  ]
}
```

**Response:** `{score, gauge_pct, grade_zh, grade_color}`

---

## Adding a New Problem

1. Add an entry to the `PROBLEMS` list in `data/problems.py` following the schema above.
2. Choose a code with the correct category prefix and the next available number.
3. Set `weight` to reflect the severity class relative to existing problems.
4. Populate at least one non-empty `causes` dimension.
5. `PROBLEM_BY_CODE` is built automatically at module load — no manual update needed.
6. Verify the problem appears in the form by running the app and visiting `/trial/new`.

---

## Modifying Scoring Logic

- **Normalization bounds**: change `RAW_MIN` / `RAW_MAX` in `config.py`. Recalculate against the worst realistic input to avoid clamping.
- **Grade thresholds**: change the `GRADE_THRESHOLDS` list in `config.py` (ordered lowest to highest).
- **Per-problem formula**: change the raw score line in `compute_score()` in `logic/scoring.py`.

---

## Testing

There are currently **no automated tests**. When adding tests:

- Use `pytest` (not `unittest`).
- Place tests in a top-level `tests/` directory.
- Test `compute_score()` and `build_root_cause_report()` as pure functions — they have no side effects.
- Use Flask's test client for route tests.

---

## Known Limitations / Future Work

- **No persistence**: `ANALYSES` resets on every server restart.
- **No authentication**: any user can view all analyses.
- **No CSRF protection**: the form has no CSRF token.
- **No input validation**: severity/frequency/impact ratings are coerced to `int` but not range-checked server-side.
- **Debug mode always on**: `app.run(debug=True)` is hardcoded; must be changed before production deployment.
- **No tests**: see Testing section above.
