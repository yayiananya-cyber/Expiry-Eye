# Technical architecture

```
Browser (React + Vite)
   │  fetch /api/*  (JSON, multipart for images; Firebase ID token if auth is on)
   ▼
Flask API  ── validators.py ── auth.py
   ├─ ocr.py ──► Tesseract ── date_parser.py          (image → text → candidate dates)
   ├─ expiry.py                                       (status + alert windows, computed per request)
   ├─ ai_recipes.py ──► Gemini REST API               (key only on the server)
   ├─ analytics.py                                    (Waste Tracker numbers)
   └─ database.py ──► Firestore: food_items, waste_logs, notifications
```

## Decisions you should be able to defend
1. **Status is never stored.** Every `GET /api/food` recomputes `days_left` and the status from `labelled_date`, so a pantry opened tomorrow is correct without a background job.
2. **OCR is a suggestion pipeline.** `/api/scan` returns fields plus `saved: false`; only `POST /api/food` writes. Three preprocessing variants (grayscale, Otsu, adaptive threshold) × two Tesseract page modes are run and merged, because label photos vary a lot.
3. **Keyword-linked date parsing.** Dates are found with regexes, then tied to the nearest keyword (USE BY, BEST BEFORE, EXP, MFG/PACKED). Manufacture dates are never suggested as the deadline. `08/12/2026` is flagged as ambiguous and the alternative reading is offered. Month-only dates use end of month and say so. Nothing is invented when no date is found.
4. **Alerts without a scheduler.** Reminder windows (`two_days_before`, `on_date`, `date_passed`) are derived on request. The dedupe key is `itemId:labelledDate:window`, stored in `notifications` when dismissed, so one alert per item per window and editing the date re-arms it.
5. **Ownership on the server.** `user_id` comes from the verified token (or the demo user), never from the body. Other users' records return 404. Firestore rules add a second layer for any direct client access.
6. **Gemini over REST with `requests`** keeps dependencies small. The prompt forbids safety claims and spoiled-food suggestions; passed-date items are excluded before the call; the reply is parsed and validated, not trusted.
7. **waste_logs** record each consumed/discarded action with the days remaining at that moment, so "consumed on or before the labelled date" stays correct even if the item is later edited. Undoing a status removes its log.
8. **Dev store is explicit.** `LocalJsonStore` exists so the app runs before Firebase is configured. `/api/health` reports the backend and the UI shows a banner; `STORE_BACKEND=firestore` disables the fallback.

## API
| Method | Path | Notes |
|---|---|---|
| GET | /api/food?status=active\|consumed\|discarded\|all | Items with computed `days_left`, `expiry_key`, `expiry_status`, sorted soonest first |
| POST | /api/food | 201; validated; owner set server-side |
| PUT | /api/food/:id | Partial update; status changes write/remove waste logs |
| DELETE | /api/food/:id | 404 if missing or not yours |
| POST | /api/scan | multipart field `image`; 400/413/415 for bad uploads; 503 if Tesseract missing |
| GET | /api/alerts | Due, undismissed reminders |
| POST | /api/alerts/dismiss | `{key}` |
| POST | /api/recipes | `{item_ids, dietary, count}`; 400 empty, 503 no key, 502/504/429 Gemini failures |
| GET | /api/analytics | Inventory counts, waste counts, category and weekly data |
| GET | /api/health, POST/DELETE /api/demo/seed | Status and sample data helpers |
