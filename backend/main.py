import os
import sqlite3
from contextlib import closing
from typing import Optional

from dotenv import load_dotenv
from fastapi import Cookie, Depends, FastAPI, File, HTTPException, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from auth import (MAX_PASSWORD, MIN_PASSWORD, USERNAME_RE, hash_password,  # noqa: E402
                  hash_token, new_token, verify_password)
from classifier import CATEGORIES, LANGUAGES, classify  # noqa: E402  (after load_dotenv)
from content import badge_status, estimate_co2, get_level, random_tip  # noqa: E402

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.getenv("ECOSCAN_DB", os.path.join(BASE_DIR, "ecoscanai.db"))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
POINTS_PER_ITEM = 10
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
SESSION_DAYS = 7
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"  # set to 1 when served over HTTPS

app = FastAPI(title="EcoScanAI")


def db_connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with closing(db_connect()) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS users (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                   salt TEXT NOT NULL, pw_hash TEXT NOT NULL,
                   created_at TEXT DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                   token_hash TEXT PRIMARY KEY,
                   user_id INTEGER NOT NULL,
                   expires_at TEXT NOT NULL
               )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS scans (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   user_id INTEGER,
                   item TEXT, material TEXT, category TEXT, bin TEXT,
                   co2 REAL DEFAULT 0,
                   created_at TEXT DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        # Upgrade databases created before accounts existed
        cols = {r["name"] for r in db.execute("PRAGMA table_info(scans)")}
        if "user_id" not in cols:
            db.execute("ALTER TABLE scans ADD COLUMN user_id INTEGER")
        db.execute("CREATE INDEX IF NOT EXISTS idx_scans_user ON scans(user_id)")
        db.commit()


init_db()


# ------------------------------------------------------------------ accounts
class Credentials(BaseModel):
    username: str
    password: str


def start_session(response: Response, user_id: int):
    token = new_token()
    with closing(db_connect()) as db:
        db.execute("DELETE FROM sessions WHERE expires_at <= datetime('now')")
        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', ?))",
            (hash_token(token), user_id, f"+{SESSION_DAYS} days"),
        )
        db.commit()
    response.set_cookie(
        "session", token, max_age=SESSION_DAYS * 86400,
        httponly=True, samesite="lax", secure=COOKIE_SECURE,
    )


def current_user(session: Optional[str] = Cookie(default=None)) -> dict:
    if not session:
        raise HTTPException(status_code=401, detail="Please log in.")
    with closing(db_connect()) as db:
        row = db.execute(
            """SELECT u.id, u.username FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = ? AND s.expires_at > datetime('now')""",
            (hash_token(session),),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    return {"id": row["id"], "username": row["username"]}


@app.post("/auth/register")
def register(creds: Credentials, response: Response):
    username = creds.username.strip()
    if not USERNAME_RE.match(username):
        raise HTTPException(status_code=400, detail="Username must be 3-30 characters: letters, numbers, _ . or -")
    if not (MIN_PASSWORD <= len(creds.password) <= MAX_PASSWORD):
        raise HTTPException(status_code=400, detail=f"Password must be {MIN_PASSWORD}-{MAX_PASSWORD} characters.")
    salt, pw_hash = hash_password(creds.password)
    try:
        with closing(db_connect()) as db:
            cur = db.execute(
                "INSERT INTO users (username, salt, pw_hash) VALUES (?, ?, ?)", (username, salt, pw_hash))
            db.commit()
            user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That username is already taken.")
    start_session(response, user_id)
    return {"username": username}


@app.post("/auth/login")
def login(creds: Credentials, response: Response):
    bad = HTTPException(status_code=401, detail="Incorrect username or password.")
    if len(creds.password) > MAX_PASSWORD:
        raise bad
    with closing(db_connect()) as db:
        row = db.execute(
            "SELECT id, username, salt, pw_hash FROM users WHERE username = ?", (creds.username.strip(),)
        ).fetchone()
    if row is None:
        hash_password(creds.password)  # same work as a real check, so timing doesn't reveal usernames
        raise bad
    if not verify_password(creds.password, row["salt"], row["pw_hash"]):
        raise bad
    start_session(response, row["id"])
    return {"username": row["username"]}


@app.post("/auth/logout")
def logout(response: Response, session: Optional[str] = Cookie(default=None)):
    if session:
        with closing(db_connect()) as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(session),))
            db.commit()
    response.delete_cookie("session")
    return {"ok": True}


@app.get("/auth/me")
def me(user: dict = Depends(current_user)):
    return {"username": user["username"]}


# ------------------------------------------------------------------ scanning
def collect_metrics(db, user_id: int) -> dict:
    """Totals used for points, levels and badges (for one user)."""
    by_cat = {r["category"]: r["n"] for r in db.execute(
        "SELECT category, COUNT(*) AS n FROM scans WHERE user_id = ? GROUP BY category", (user_id,))}
    total = sum(by_cat.values())
    co2 = db.execute(
        "SELECT COALESCE(SUM(co2), 0) FROM scans WHERE user_id = ?", (user_id,)).fetchone()[0]
    return {
        "total_items": total,
        "recycle_count": by_cat.get("recycle", 0),
        "reuse_count": by_cat.get("reuse", 0),
        "reduce_count": by_cat.get("reduce", 0),
        "co2_saved": co2,
    }


@app.post("/classify")
async def classify_image(
    file: UploadFile = File(...), lang: str = "en", user: dict = Depends(current_user)
):
    if lang not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language. Use one of: {', '.join(LANGUAGES)}")
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image too large (max 8 MB).")
    try:
        result = classify(data, file.content_type, lang)
    except Exception as e:  # keep the API from crashing on model/JSON errors
        raise HTTPException(status_code=502, detail=f"Classification failed: {e}")

    for item in result["items"]:
        item["co2_kg"] = estimate_co2(item["material"], item["category"])

    new_badges = []
    if result["items"]:
        with closing(db_connect()) as db:
            before = {b["id"] for b in badge_status(collect_metrics(db, user["id"])) if b["earned"]}
            db.executemany(
                "INSERT INTO scans (user_id, item, material, category, bin, co2) VALUES (?, ?, ?, ?, ?, ?)",
                [(user["id"], i["item"], i["material"], i["category"], i["bin"], i["co2_kg"])
                 for i in result["items"]],
            )
            db.commit()
            after = [b for b in badge_status(collect_metrics(db, user["id"])) if b["earned"]]
            new_badges = [b for b in after if b["id"] not in before]

    result["points_earned"] = len(result["items"]) * POINTS_PER_ITEM
    result["co2_total_kg"] = round(sum(i["co2_kg"] for i in result["items"]), 3)
    result["tip"] = random_tip()
    result["new_badges"] = new_badges
    return result


@app.get("/stats")
def stats(limit: int = 20, user: dict = Depends(current_user)):
    limit = max(1, min(limit, 100))
    with closing(db_connect()) as db:
        metrics = collect_metrics(db, user["id"])
        rows = db.execute(
            """SELECT item, material, category, bin, co2, created_at FROM scans
               WHERE user_id = ? ORDER BY id DESC LIMIT ?""",
            (user["id"], limit),
        ).fetchall()
    points = metrics["total_items"] * POINTS_PER_ITEM
    return {
        "points": points,
        "level": get_level(points),
        "total_items": metrics["total_items"],
        "by_category": {c: metrics[f"{c}_count"] for c in CATEGORIES},
        "co2_saved_kg": round(metrics["co2_saved"], 2),
        "badges": badge_status(metrics),
        "history": [dict(r) for r in rows],
    }


@app.delete("/history")
def reset_history(user: dict = Depends(current_user)):
    with closing(db_connect()) as db:
        db.execute("DELETE FROM scans WHERE user_id = ?", (user["id"],))
        db.commit()
    return {"ok": True}


# Serve the frontend from the same server (no CORS setup needed). Keep this last.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
