"""Waste classification: Gemini Vision (or a mock when no API key is set).

classify() always returns a cleaned-up dict:
    {"items": [...], "summary": "...", "mock": bool}
"""
import json
import os

LANGUAGES = {"en": "English", "te": "Telugu", "hi": "Hindi"}
CATEGORIES = ("reduce", "reuse", "recycle")
MATERIALS = ("plastic", "paper", "cardboard", "glass", "metal", "organic",
             "e-waste", "textile", "hazardous", "other")
MAX_ITEMS = 5

PROMPT = """You are a waste segregation assistant for India.
Look at the image and identify up to 5 distinct waste items.
Reply ONLY with JSON in exactly this shape:
{
  "items": [
    {
      "item": "short name of the item",
      "material": "plastic" | "paper" | "cardboard" | "glass" | "metal" | "organic" | "e-waste" | "textile" | "hazardous" | "other",
      "category": "reduce" | "reuse" | "recycle",
      "bin": "which bin to use (e.g. dry waste, wet waste, e-waste, hazardous)",
      "instructions": "one or two sentences on how to dispose of it",
      "reuse_ideas": ["idea 1", "idea 2"]
    }
  ],
  "summary": "one friendly sentence about what you saw"
}
If there is no waste item in the image, return an empty "items" list and explain in "summary".
Write "item", "bin", "instructions", "reuse_ideas" and "summary" in __LANGUAGE__.
Keep the JSON keys and the "material" and "category" values in English exactly as listed."""


def mock_classify() -> dict:
    """Fixed response used when no API key is set (good for testing the UI)."""
    return {
        "mock": True,
        "summary": "Demo mode: this is a fixed example result.",
        "items": [
            {
                "item": "plastic bottle",
                "material": "plastic",
                "category": "recycle",
                "bin": "dry waste",
                "instructions": "Empty it, rinse it, crush it and put it in the dry waste bin.",
                "reuse_ideas": ["Use it as a plant pot", "Make a bird feeder"],
            },
            {
                "item": "old newspaper",
                "material": "paper",
                "category": "reuse",
                "bin": "dry waste",
                "instructions": "Keep it dry and clean so it can be recycled if you can't reuse it.",
                "reuse_ideas": ["Use it as gift wrap", "Clean windows with it"],
            },
        ],
    }


def gemini_classify(image_bytes: bytes, mime_type: str, language: str) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            PROMPT.replace("__LANGUAGE__", language),
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    text = (response.text or "").strip()
    if text.startswith("```"):  # just in case the model wraps the JSON in a code fence
        text = text.strip("`").removeprefix("json").strip()
    return json.loads(text)


def _text(value, limit=300) -> str:
    return str(value or "").strip()[:limit]


def normalize(raw) -> dict:
    """Make model output safe and predictable: fixed keys, valid categories, max 5 items."""
    if not isinstance(raw, dict):
        raw = {}
    items = raw.get("items")
    if items is None and "item" in raw:  # tolerate the old single-item shape
        items = [raw]

    cleaned = []
    for it in (items or [])[:MAX_ITEMS]:
        if not isinstance(it, dict):
            continue
        category = _text(it.get("category"), 20).lower()
        material = _text(it.get("material"), 20).lower()
        ideas = it.get("reuse_ideas")
        ideas = [_text(i, 120) for i in ideas][:3] if isinstance(ideas, list) else []
        cleaned.append({
            "item": _text(it.get("item"), 80) or "unknown item",
            "material": material if material in MATERIALS else "other",
            "category": category if category in CATEGORIES else "recycle",
            "bin": _text(it.get("bin"), 60),
            "instructions": _text(it.get("instructions")),
            "reuse_ideas": [i for i in ideas if i],
        })
    return {"items": cleaned, "summary": _text(raw.get("summary")), "mock": bool(raw.get("mock"))}


def classify(image_bytes: bytes, mime_type: str, lang: str = "en") -> dict:
    if not os.getenv("GEMINI_API_KEY"):
        return normalize(mock_classify())
    language = LANGUAGES.get(lang, "English")
    return normalize(gemini_classify(image_bytes, mime_type, language))
