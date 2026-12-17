from fastapi.testclient import TestClient

from conftest import make_user_client
from main import app

FAKE_IMAGE = ("photo.jpg", b"not-a-real-image", "image/jpeg")


def test_register_logs_you_in(client):
    r = client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["username"].startswith("user_")


def test_duplicate_username_rejected_case_insensitive(client):
    name = client.get("/auth/me").json()["username"]
    other = TestClient(app)
    r = other.post("/auth/register", json={"username": name.upper(), "password": "secret123"})
    assert r.status_code == 409


def test_invalid_username_and_short_password(anon):
    assert anon.post("/auth/register", json={"username": "a b", "password": "secret123"}).status_code == 400
    assert anon.post("/auth/register", json={"username": "validname", "password": "123"}).status_code == 400


def test_login_wrong_and_right_password(client):
    name = client.get("/auth/me").json()["username"]
    other = TestClient(app)
    assert other.post("/auth/login", json={"username": name, "password": "wrong"}).status_code == 401
    assert other.post("/auth/login", json={"username": "nobody_here", "password": "x"}).status_code == 401
    assert other.post("/auth/login", json={"username": name, "password": "secret123"}).status_code == 200
    assert other.get("/auth/me").status_code == 200


def test_logout_ends_session(client):
    assert client.post("/auth/logout").status_code == 200
    assert client.get("/auth/me").status_code == 401


def test_protected_routes_need_login(anon):
    assert anon.get("/stats").status_code == 401
    assert anon.delete("/history").status_code == 401
    assert anon.post("/classify", files={"file": FAKE_IMAGE}).status_code == 401


def test_users_cannot_see_each_others_scans(client):
    client.post("/classify", files={"file": FAKE_IMAGE})
    assert client.get("/stats").json()["total_items"] == 2
    stranger = make_user_client()
    assert stranger.get("/stats").json()["total_items"] == 0


def test_password_is_not_stored_in_plain_text(client):
    import sqlite3
    import os
    with sqlite3.connect(os.environ["ECOSCAN_DB"]) as db:
        rows = db.execute("SELECT pw_hash FROM users").fetchall()
    assert rows and all("secret123" not in r[0] for r in rows)
