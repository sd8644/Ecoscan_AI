import os
import sqlite3
from contextlib import closing

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from classifier import classify  # noqa: E402  (after load_dotenv)

DB_PATH = os.path.join(os.path.dirname(__file__), "scans.db")
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
POINTS_PER_SCAN = 10

app = FastAPI(title="EcoScanAI")


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS scans (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   item TEXT, category TEXT, bin TEXT,
                   created_at TEXT DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        db.commit()


init_db()


@app.post("/classify")
async def classify_image(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large (max 8 MB).")
    try:
        result = classify(data, file.content_type)
    except Exception as e:  # keep the API from crashing on model/JSON errors
        raise HTTPException(status_code=502, detail=f"Classification failed: {e}")

    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute(
            "INSERT INTO scans (item, category, bin) VALUES (?, ?, ?)",
            (result.get("item"), result.get("category"), result.get("bin")),
        )
        db.commit()
    return result


@app.get("/history")
def history(limit: int = 20):
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT item, category, bin, created_at FROM scans ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        total = db.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
    return {"points": total * POINTS_PER_SCAN, "scans": [dict(r) for r in rows]}


# Serve the frontend from the same server (no CORS setup needed). Keep this last.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
