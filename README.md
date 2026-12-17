# ♻️ EcoScanAI

![Tests](https://github.com/YOUR-USERNAME/EcoScanAI/actions/workflows/tests.yml/badge.svg)

**Snap it. Sort it. Save the planet.** EcoScanAI looks at a photo of waste and tells you whether to **reduce, reuse or recycle** each item, which bin it belongs in, and how to dispose of it. You earn points, level up, unlock badges and see a rough estimate of the CO₂ you've helped avoid.

An AI-powered waste segregation app on the Swachh Bharat theme, built from scratch as a learning project.

## Features
- 📷 **Upload, drag & drop, or live camera capture**
- 🧠 **Multi-item detection:** up to 5 items per photo, each with material, bin, instructions and reuse ideas
- 🌐 **English, Telugu and Hindi** output
- 🌍 **Eco-impact dashboard:** items sorted, points, rough CO₂e estimate, category breakdown
- 🏅 **Levels and badges** (Seedling → Forest)
- 💡 **Daily eco tips**, plus a link to find recycling centres nearby
- 🔐 **Login system:** sign up / log in / log out, with each user's scans, points and badges kept separate
- 🎨 **Polished UI:** animated login page, scanning animation, confetti on new badges, count-up stats
- 🧪 **Automated tests** (pytest) and CI with GitHub Actions
- 🌗 Light and dark mode

## Tech stack
- **Backend:** Python, FastAPI, SQLite
- **AI:** Google Gemini Vision API (a built-in demo mode runs when no key is set)
- **Frontend:** plain HTML, CSS and JavaScript

## Project structure
```
EcoScanAI/
├── backend/
│   ├── main.py            # API endpoints, accounts + database
│   ├── auth.py            # password hashing + session tokens
│   ├── classifier.py      # Gemini prompt, output cleaning, demo mode
│   ├── content.py         # loads data files, levels, badges, CO2 estimates
│   ├── data/              # ✏️ easy-to-edit content (JSON)
│   │   ├── eco_tips.json
│   │   ├── badges.json
│   │   ├── levels.json
│   │   └── impact.json
│   └── tests/
├── frontend/              # login.html, index.html, style.css, app.js, login.js, theme.js
└── .github/workflows/     # CI
```

## Run it locally
```bash
python -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
# .venv\Scripts\activate           # Command Prompt / PowerShell
# source .venv/bin/activate        # macOS / Linux

pip install -r backend/requirements.txt

cp .env.example .env               # optional: add your Gemini key
cd backend
uvicorn main:app --reload
```
Open http://localhost:8000, create an account on the sign-up tab, and you're in. Without a key you'll see a fixed demo result. Get a free key at https://aistudio.google.com/app/apikey and put it in `.env` for real results. API docs are at http://localhost:8000/docs.

## Customise it (no coding needed)
These files in `backend/data/` can be edited right on GitHub (click the ✏️ pencil icon). Changes apply on the next request:

| File | What it controls |
|---|---|
| `eco_tips.json` | The tips shown after each scan |
| `badges.json` | Badge names, icons and unlock targets |
| `levels.json` | Level names and the points needed |
| `impact.json` | The CO₂e estimates per material (rough placeholders) |

## API
| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create an account (`username`, `password`) and log in |
| POST | `/auth/login` | Log in |
| POST | `/auth/logout` | Log out |
| GET | `/auth/me` | Current user (401 if not logged in) |
| POST | `/classify?lang=en\|te\|hi` | Upload an image (`file` field, login required); returns items, points, CO₂e estimate, tip, new badges |
| GET | `/stats` | Points, level, category counts, badges, recent history |
| DELETE | `/history` | Reset all data |

## Run the tests
```bash
pip install -r backend/requirements-dev.txt
cd backend
pytest
```

## About the login system
Passwords are hashed with PBKDF2-HMAC-SHA256 (salted, 200,000 rounds) and never stored in plain text. Sessions use a random token in an `HttpOnly` cookie, and only a hash of the token is stored in the database. This is a good foundation for a learning project, but before a public deployment you should add HTTPS (and set `COOKIE_SECURE=1`), rate limiting on login attempts, and password reset by email.

## Roadmap
- [ ] Train my own classifier on the TrashNet dataset instead of using an API
- [x] User accounts (login / sign up)
- [ ] Shared leaderboard between users
- [ ] Sourced CO₂ figures for `impact.json`
- [ ] Deploy (Render + Vercel)
- [ ] Offline mode / installable web app (PWA)

## Disclaimer
AI can misidentify items, and local recycling rules vary. Always check your municipality's guidelines. CO₂e numbers are rough illustrations.

## License
MIT
