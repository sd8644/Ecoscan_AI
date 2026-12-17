"""Waste classification logic.

Stage 2: mock_classify() returns a fixed answer so you can test the whole app.
Stage 3: gemini_classify() sends the image to Gemini Vision.
"""
import json
import os

PROMPT = """You are a waste segregation assistant for India.
Look at the image and identify the main waste item.
Reply ONLY with JSON in exactly this shape:
{
  "item": "short name of the item",
  "category": "reduce" | "reuse" | "recycle",
  "bin": "which bin to use (e.g. dry waste, wet waste, e-waste, hazardous)",
  "instructions": "one or two sentences on how to dispose of it",
  "reuse_ideas": ["idea 1", "idea 2"]
}
If the image has no waste item, set "item" to "unknown" and explain in "instructions"."""


def mock_classify() -> dict:
    """Fixed response used when no API key is set (good for testing the UI)."""
    return {
        "item": "plastic bottle (mock result)",
        "category": "recycle",
        "bin": "dry waste",
        "instructions": "Empty it, rinse it, crush it and put it in the dry waste bin.",
        "reuse_ideas": ["Use it as a plant pot", "Make a bird feeder"],
    }


def gemini_classify(image_bytes: bytes, mime_type: str) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            PROMPT,
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)


def classify(image_bytes: bytes, mime_type: str) -> dict:
    if not os.getenv("GEMINI_API_KEY"):
        return mock_classify()
    return gemini_classify(image_bytes, mime_type)
