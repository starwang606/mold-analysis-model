/**
 * Trial Form — Live Interactions
 * Handles: category accordion, slider updates, live score preview
 */

// ── Problem weights from server (embedded via inline Jinja is avoided;
//    instead we fetch from /api/problem/<code> on first check, or use
//    a lightweight local approximation for instant feedback) ──────────

// Local scoring constants (mirror Python logic)
const RAW_MIN = 0.1, RAW_MAX = 3750.0, SCORE_MIN = 50, SCORE_MAX = 300;
const GRADES = [
  [80,  "优秀", "#27ae60"],
  [120, "良好", "#2ecc71"],
  [160, "一般", "#f39c12"],
  [200, "较差", "#e67e22"],
  [301, "严重", "#e74c3c"],
];

// Problem weight cache (loaded on first toggle)
const weightCache = {};

// Track selected problems
const selectedProblems = {};  // code → {sev, freq, imp}
const catCounts = {};         // category → count

// ── Category accordion ─────────────────────────────────────────────
function toggleCat(id) {
  const el = document.getElementById(id);
  el.classList.toggle("open");
}

// Open first category by default
document.addEventListener("DOMContentLoaded", () => {
  const firstCat = document.querySelector(".category-body");
  if (firstCat) firstCat.classList.add("open");
});

// ── Slider update ──────────────────────────────────────────────────
function updateSlider(input, valId) {
  // Update displayed value
  document.getElementById(valId).textContent = input.value;
  // Update CSS gradient fill
  const pct = ((input.value - 1) / 4) * 100;
  input.style.setProperty("--val", pct + "%");
  // Update selected problem rating
  const code = input.name.replace(/^(sev|freq|imp)_/, "");
  if (selectedProblems[code]) {
    const field = input.name.startsWith("sev") ? "sev"
                : input.name.startsWith("freq") ? "freq" : "imp";
    selectedProblems[code][field] = parseInt(input.value, 10);
    scheduleLiveScore();
  }
}

// ── Problem checkbox ───────────────────────────────────────────────
function toggleProblem(code) {
  const chk = document.getElementById("chk_" + code);
  chk.checked = !chk.checked;
  // Determine category from row's badge text (simplest approach)
  const catEl = document.querySelector("#row-" + code + " .badge-cat");
  const cat = catEl ? catEl.textContent.trim() : "";
  onCheck(code, cat);
}

function onCheck(code, cat) {
  const chk = document.getElementById("chk_" + code);
  const slidersEl = document.getElementById("sliders-" + code);

  if (chk.checked) {
    slidersEl.classList.add("open");
    const sev  = parseInt(document.getElementById("sev_"  + code).value, 10);
    const freq = parseInt(document.getElementById("freq_" + code).value, 10);
    const imp  = parseInt(document.getElementById("imp_"  + code).value, 10);
    selectedProblems[code] = { sev, freq, imp, cat };
    catCounts[cat] = (catCounts[cat] || 0) + 1;
  } else {
    slidersEl.classList.remove("open");
    if (selectedProblems[code]) {
      const c = selectedProblems[code].cat || cat;
      if (catCounts[c]) catCounts[c] = Math.max(0, catCounts[c] - 1);
    }
    delete selectedProblems[code];
  }

  updateCatBadge(cat);
  updateSubmitState();
  scheduleLiveScore();
}

function updateCatBadge(cat) {
  const badge = document.getElementById("badge-" + cat);
  if (badge) badge.textContent = "已选 " + (catCounts[cat] || 0) + " 项";
}

function updateSubmitState() {
  const count = Object.keys(selectedProblems).length;
  document.getElementById("total-count").textContent = count;
  document.getElementById("submit-btn").disabled = (count === 0);
}

// ── Live score preview ─────────────────────────────────────────────
let scoreTimer = null;
function scheduleLiveScore() {
  clearTimeout(scoreTimer);
  scoreTimer = setTimeout(fetchLiveScore, 300);
}

async function fetchLiveScore() {
  const problems = Object.entries(selectedProblems).map(([code, v]) => ({
    code,
    severity:  v.sev,
    frequency: v.freq,
    impact:    v.imp,
  }));

  if (problems.length === 0) {
    document.getElementById("live-score").textContent = "—";
    document.getElementById("live-grade").textContent = "—";
    document.getElementById("live-grade").style.background = "#95a5a6";
    document.getElementById("live-count").textContent = "尚未选择任何问题";
    return;
  }

  try {
    const resp = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ problems }),
    });
    const data = await resp.json();
    document.getElementById("live-score").textContent = data.score + "%";
    document.getElementById("live-grade").textContent = data.grade_zh;
    document.getElementById("live-grade").style.background = data.grade_color;
    document.getElementById("live-count").textContent =
      "已选 " + problems.length + " 个问题";
  } catch (e) {
    // Fallback: local approximation
    const score = localScore(problems);
    const [label, color] = getGrade(score);
    document.getElementById("live-score").textContent = score.toFixed(1) + "%";
    document.getElementById("live-grade").textContent = label;
    document.getElementById("live-grade").style.background = color;
    document.getElementById("live-count").textContent =
      "已选 " + problems.length + " 个问题";
  }
}

function localScore(problems) {
  // Approximate: use weight=0.6 for all (average) when cache unavailable
  let raw = problems.reduce((s, p) => {
    const w = weightCache[p.code] || 0.6;
    return s + w * p.severity * p.frequency * p.impact;
  }, 0);
  const clamped = Math.max(RAW_MIN, Math.min(raw, RAW_MAX));
  return SCORE_MIN + (clamped - RAW_MIN) / (RAW_MAX - RAW_MIN) * (SCORE_MAX - SCORE_MIN);
}

function getGrade(score) {
  for (const [thr, label, color] of GRADES) {
    if (score < thr) return [label, color];
  }
  return ["严重", "#e74c3c"];
}

// Initialise slider gradients on page load
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("input[type=range]").forEach(input => {
    const pct = ((input.value - 1) / 4) * 100;
    input.style.setProperty("--val", pct + "%");
  });
});
