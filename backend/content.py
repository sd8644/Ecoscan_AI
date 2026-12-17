"""Loads the editable JSON files in backend/data/ and does the small calculations on them.

The files are re-read on every request, so you can edit them and just refresh the page.
"""
import json
import os
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def load_json(name, default):
    try:
        with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def random_tip() -> str:
    tips = load_json("eco_tips.json", [])
    return random.choice(tips) if tips else ""


def estimate_co2(material: str, category: str) -> float:
    """Very rough kg CO2e avoided for one item (see data/impact.json)."""
    impact = load_json("impact.json", {})
    materials = impact.get("materials", {})
    base = materials.get(material, materials.get("other", 0.0))
    multiplier = impact.get("category_multiplier", {}).get(category, 0.0)
    return round(float(base) * float(multiplier), 3)


def get_level(points: int) -> dict:
    levels = load_json("levels.json", None) or [{"name": "Seedling", "icon": "🌱", "min_points": 0}]
    levels = sorted(levels, key=lambda lv: lv["min_points"])
    current = levels[0]
    for lv in levels:
        if points >= lv["min_points"]:
            current = lv
    nxt = next((lv for lv in levels if lv["min_points"] > points), None)
    if nxt is None:
        progress = 100
    else:
        span = nxt["min_points"] - current["min_points"]
        progress = int((points - current["min_points"]) / span * 100)
    return {
        "name": current["name"],
        "icon": current.get("icon", ""),
        "points": points,
        "next_name": nxt["name"] if nxt else None,
        "next_at": nxt["min_points"] if nxt else None,
        "progress": progress,
    }


def badge_status(metrics: dict) -> list:
    result = []
    for badge in load_json("badges.json", []):
        value = metrics.get(badge.get("metric"), 0)
        result.append({**badge, "earned": value >= badge.get("threshold", 0), "value": round(value, 2)})
    return result
