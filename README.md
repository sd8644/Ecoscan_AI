# ♻️ EcoScanAI

Upload or capture a photo of a waste item and the app tells you whether to **reduce, reuse or recycle** it, which bin to use, and how to dispose of it. Every scan earns points and is saved to a history.

An AI-powered waste segregation app (Swachh Bharat theme), built from scratch as a learning project.

## Tech stack
- **Backend:** Python, FastAPI, SQLite
- **AI:** Google Gemini Vision API (falls back to a mock result if no API key is set)
- **Frontend:** plain HTML/CSS/JavaScript (camera capture + upload)

## Run it locally

```bash
# 1. Create a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux

# 2. Install dependencies
pip install -r backend/requirements.txt

# 3. (Optional) add your Gemini key
copy .env.example .env          # Windows  (cp on macOS/Linux)
# then edit .env and paste your key from https://aistudio.google.com/app/apikey

# 4. Start the server
cd backend
uvicorn main:app --reload
```

Open http://localhost:8000. Without an API key you'll get a fixed mock result, which is useful for testing the UI. Interactive API docs are at http://localhost:8000/docs.

## API
| Method | Path | Description |
|---|---|---|
| POST | `/classify` | Upload an image (`file` field), returns item, category, bin, instructions, reuse ideas |
| GET | `/history` | Recent scans and total points |

## Roadmap
- [ ] Train my own classifier (TrashNet dataset) instead of using an API
- [ ] User accounts and a real leaderboard
- [ ] Local-language output (Telugu / Hindi)
- [ ] Multiple items per photo
- [ ] Deploy (Render + Vercel)
- [ ] pytest tests

## License
MIT
