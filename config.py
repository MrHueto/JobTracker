"""
JobTracker — Configuration & Constants
"""

import os

# ─── Sites & Defaults ──────────────────────────────────────────────
DEFAULT_SITES: list[str] = ["linkedin"]
DEFAULT_LOCATION: str = "Spain"
DEFAULT_HOURS_OLD: int = 72
DEFAULT_MAX_RESULTS: int = 25
DEFAULT_DELAY: float = 2.0

# ─── Job Status Workflow ───────────────────────────────────────────
JOB_STATUSES: list[str] = ["new", "saved", "applied", "discarded"]

STATUS_COLORS: dict[str, str] = {
    "new":       "#6366F1",   # Indigo
    "saved":     "#F59E0B",   # Amber
    "applied":   "#10B981",   # Emerald
    "discarded": "#EF4444",   # Red
}

STATUS_ICONS: dict[str, str] = {
    "new":       "🆕",
    "saved":     "⭐",
    "applied":   "✅",
    "discarded": "❌",
}

# ─── Locations ─────────────────────────────────────────────────────
LOCATIONS: list[str] = [
    "Spain",
    "Madrid, Spain",
    "Barcelona, Spain",
    "Remote",
    "Europe",
    "United States",
    "United Kingdom",
    "Germany",
]

# ─── Job Types ─────────────────────────────────────────────────────
JOB_TYPES: list[str | None] = [None, "fulltime", "parttime", "contract", "internship"]
JOB_TYPE_LABELS: dict[str | None, str] = {
    None:         "Todos",
    "fulltime":   "Tiempo completo",
    "parttime":   "Medio tiempo",
    "contract":   "Contrato",
    "internship": "Prácticas",
}

# ─── Hours Old Options ─────────────────────────────────────────────
HOURS_OLD_OPTIONS: dict[str, int] = {
    "24 horas":  24,
    "48 horas":  48,
    "72 horas":  72,
    "1 semana":  168,
    "2 semanas": 336,
}

# ─── Database ──────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH  = os.path.join(DATA_DIR, "jobtracker.db")

# ─── Available Scraping Sites ──────────────────────────────────────
AVAILABLE_SITES: list[str] = [
    "linkedin",
    "indeed",
    "glassdoor",
]
