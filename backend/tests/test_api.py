FAKE_IMAGE = ("photo.jpg", b"not-a-real-image", "image/jpeg")


def test_classify_returns_items_points_and_tip(client):
    r = client.post("/classify", files={"file": FAKE_IMAGE})
    assert r.status_code == 200
    data = r.json()
    assert data["mock"] is True
    assert len(data["items"]) == 2
    assert data["points_earned"] == 20
    assert data["co2_total_kg"] > 0
    assert data["tip"]


def test_rejects_non_image(client):
    r = client.post("/classify", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_rejects_unknown_language(client):
    r = client.post("/classify?lang=xx", files={"file": FAKE_IMAGE})
    assert r.status_code == 400


def test_stats_and_badges_after_scan(client):
    client.post("/classify", files={"file": FAKE_IMAGE})
    s = client.get("/stats").json()
    assert s["total_items"] == 2
    assert s["points"] == 20
    assert s["by_category"]["recycle"] == 1
    assert s["by_category"]["reuse"] == 1
    earned = {b["id"] for b in s["badges"] if b["earned"]}
    assert "first_scan" in earned
    assert len(s["history"]) == 2


def test_new_badge_reported_only_once(client):
    first = client.post("/classify", files={"file": FAKE_IMAGE}).json()
    second = client.post("/classify", files={"file": FAKE_IMAGE}).json()
    assert "first_scan" in {b["id"] for b in first["new_badges"]}
    assert "first_scan" not in {b["id"] for b in second["new_badges"]}


def test_reset_clears_history(client):
    client.post("/classify", files={"file": FAKE_IMAGE})
    client.delete("/history")
    assert client.get("/stats").json()["total_items"] == 0


def test_frontend_is_served(client):
    assert client.get("/").status_code == 200
    assert client.get("/login.html").status_code == 200
    assert client.get("/app.js").status_code == 200
    assert client.get("/style.css").status_code == 200
