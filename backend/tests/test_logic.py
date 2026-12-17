from classifier import normalize
from content import estimate_co2, get_level


def test_normalize_fixes_bad_model_output():
    raw = {
        "items": [
            {"item": "Bottle", "material": "Unobtainium", "category": "COMPOST", "reuse_ideas": "not a list"},
            "garbage",
        ]
    }
    out = normalize(raw)
    assert len(out["items"]) == 1
    item = out["items"][0]
    assert item["material"] == "other"       # unknown material -> other
    assert item["category"] == "recycle"     # unknown category -> default
    assert item["reuse_ideas"] == []


def test_normalize_limits_to_five_items():
    raw = {"items": [{"item": f"x{i}", "category": "reuse", "material": "paper"} for i in range(9)]}
    assert len(normalize(raw)["items"]) == 5


def test_normalize_accepts_old_single_item_shape():
    out = normalize({"item": "can", "material": "metal", "category": "recycle"})
    assert out["items"][0]["item"] == "can"


def test_normalize_handles_junk():
    assert normalize(None)["items"] == []
    assert normalize("oops")["items"] == []


def test_estimate_co2():
    assert estimate_co2("plastic", "recycle") == 0.1
    assert estimate_co2("plastic", "reuse") == 0.15
    assert estimate_co2("hazardous", "recycle") == 0.0
    assert estimate_co2("nonsense", "recycle") > 0   # falls back to "other"


def test_levels():
    assert get_level(0)["name"] == "Seedling"
    assert get_level(60)["name"] == "Sprout"
    top = get_level(5000)
    assert top["next_name"] is None and top["progress"] == 100
