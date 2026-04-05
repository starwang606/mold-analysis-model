# Scoring normalization bounds
RAW_MIN = 0.1
RAW_MAX = 3750.0
SCORE_MIN = 50.0
SCORE_MAX = 300.0

# Grade thresholds (score < threshold → grade)
GRADES = [
    (80,  "优秀", "Excellent", "#27ae60"),
    (120, "良好", "Good",      "#2ecc71"),
    (160, "一般", "Average",   "#f39c12"),
    (200, "较差", "Poor",      "#e67e22"),
    (301, "严重", "Critical",  "#e74c3c"),
]

# Problem categories
CATEGORIES = ["尺寸", "外观", "结构", "功能", "工艺"]

# 人机料法环 dimensions
DIMENSIONS = ["人", "机", "料", "法", "环"]

DIMENSION_COLORS = {
    "人": "#3498db",
    "机": "#e67e22",
    "料": "#9b59b6",
    "法": "#27ae60",
    "环": "#e74c3c",
}

DIMENSION_ICONS = {
    "人": "👤",
    "机": "⚙",
    "料": "🧱",
    "法": "📋",
    "环": "🌡",
}
