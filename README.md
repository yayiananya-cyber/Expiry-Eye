# ExpiryEye
**Scan it. Track it. Save it.** An AI-assisted food inventory and waste-prevention web app.

Scan a food label with OCR, confirm the printed date, keep a digital pantry, get date-based reminders,
turn ingredients into recipe ideas with Gemini, and see what you consumed or discarded.

> ExpiryEye tracks dates *printed on packaging*. It does not inspect food and cannot tell whether food is safe to eat.

## What is in the box

| Area | Implementation |
|---|---|
| Frontend | React 18 + Vite, regular CSS, Recharts, Lucide icons, React Router |
| Backend | Python + Flask REST API (`backend/`) |
| Database | Firebase Firestore (`food_items`, `waste_logs`, `notifications`) |
| OCR | Tesseract via `pytesseract`, preprocessing with Pillow + OpenCV |
| AI | Gemini API, called server-side only (`backend/ai_recipes.py`) |
| Auth (optional) | Firebase Authentication, ID token verified in Flask, owner checked on every record |

Pages: Dashboard, Digital Pantry, Smart Scan, Expiry Radar, Recipe Rescue, Waste Tracker, Storage Assistant, Settings.

## Project layout
```
ExpiryEye/
  frontend/src/{components,pages,services}, App.jsx, main.jsx
  backend/app.py          routes + error handling
          ocr.py          upload validation, preprocessing, Tesseract
          date_parser.py  finds dates, links them to EXP / USE BY / BEST BEFORE / MFG
          expiry.py       status maths + in-app alert windows
          ai_recipes.py   Gemini REST call, prompt, response validation
          analytics.py    Waste Tracker numbers
          database.py     Firestore store (+ clearly flagged local dev store)
          validators.py, auth.py, sample_data.py, tests/
  firestore.rules, firebase.json
  docs/  ARCHITECTURE.md  TESTING_REPORT.md  DEMO_AND_PITCH.md  JUDGE_QA.md  demo_labels/
```

## Setup

### 1. Prerequisites
Python 3.10+, Node 18+, and the **Tesseract OCR program** (pip cannot install it):
- Windows: install from https://github.com/UB-Mannheim/tesseract/wiki and add it to PATH
  (or set `pytesseract.pytesseract.tesseract_cmd` in `ocr.py`).
- macOS: `brew install tesseract`
- Ubuntu/Debian: `sudo apt install tesseract-ocr`

### 2. Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit it
python app.py                                          # http://127.0.0.1:5000
```
With no Firebase credentials, `STORE_BACKEND=auto` uses a **local JSON file for development** and the app shows a
banner saying so. It never pretends to be Firestore. Set up Firestore (below) for real persistence.

### 3. Frontend
```bash
cd frontend
npm install
npm run dev                                            # http://localhost:5173 (proxies /api to Flask)
```

### 4. Firebase / Firestore
1. Create a project at https://console.firebase.google.com and add **Firestore Database** (production mode).
2. Project settings > Service accounts > **Generate new private key**. Save it as
   `backend/firebase-service-account.json` (it is git-ignored) and set
   `GOOGLE_APPLICATION_CREDENTIALS=./firebase-service-account.json` in `backend/.env`.
3. Set `STORE_BACKEND=firestore` to make misconfiguration fail loudly instead of falling back.
4. Publish the security rules: `firebase deploy --only firestore:rules` (uses `firestore.rules`), or paste the file into
   Firestore > Rules.
5. Collections are created automatically on first write. Optional index: none required (queries filter on `user_id` only).

### 5. Optional sign-in (private pantries)
1. Firebase console > Authentication > enable **Email/Password**. Add a Web app and copy its config.
2. `frontend/.env`: `VITE_AUTH_ENABLED=true` plus the four `VITE_FIREBASE_*` values (these web identifiers are public by design).
3. `backend/.env`: `AUTH_REQUIRED=true`. Flask then verifies the Firebase ID token on every request, takes `user_id` from the
   token (never from the request body), and returns 404 for records owned by someone else.

### 6. Gemini
Create a key at https://aistudio.google.com/apikey and set `GEMINI_API_KEY` in `backend/.env` (server only). Optionally set
`GEMINI_MODEL` (default `gemini-2.5-flash`; change it if Google retires that name).

## Using the demo data
Settings > **Load sample data** adds 10 items labelled "Sample" with dates relative to today (every reminder group) and a short
history for the Waste Tracker. **Remove sample data** deletes them. Ready-made label images for the OCR demo are in `docs/demo_labels/`.

## Expiry rules (from the project guide, section 7)
Days = labelled date − today (calendar days), recalculated on every request:
`< 0` Date passed · `0–2` Urgent · `3–5` Expiring soon · `> 5` Fresh · no date → No date.
These are reminder groups, not food-safety verdicts. *(The guide's feature text says "one to five days" for Expiring soon, but its
code in section 7 uses 3–5 because 0–2 is Urgent. We followed the code.)* The list is sorted soonest-first, so passed dates appear first.

## Tests
```bash
cd backend && python -m unittest discover -s tests -t . -v
```
See `docs/TESTING_REPORT.md` for exactly what has and has not been executed.

## Deployment
- **Backend**: build `backend/Dockerfile` (installs Tesseract) and deploy to Render, Railway, Fly.io or Google Cloud Run. Set the env
  vars from `.env.example` as platform secrets (use `FIREBASE_CREDENTIALS_JSON` instead of a file), and set
  `CORS_ORIGINS` to your frontend URL.
- **Frontend**: `npm run build`, then host `frontend/dist` on Netlify, Vercel or Firebase Hosting with
  `VITE_API_URL=https://<your-backend>` set at build time. Add an SPA rewrite of all paths to `/index.html`.
- The Dockerfile and deployment steps were written but **not executed** in the build environment.

## Safety and honesty rules built in
- OCR results are suggestions: never saved until the user confirms; ambiguity, month-only dates and several dates are shown, not hidden.
- Use-by, best-before and other dates are stored separately (`date_type`).
- Items whose labelled date has passed are not sent to Gemini; recipe output carries a "not a food-safety check" notice.
- Waste Tracker counts only what the user marked; it makes no money, carbon or "waste prevented" claims.
- Storage guidance is a short general set that must be reviewed against an official source (e.g. USDA FoodKeeper) before production use.
- Secrets live in server environment variables; none are in the frontend or Git.
