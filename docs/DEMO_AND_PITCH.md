# Demo plan and three-minute pitch

## Before you present
1. Start backend and frontend. Open **Settings → Load sample data** (items are labelled "Sample").
2. Confirm Settings shows Storage = Firestore and Gemini = Ready. If either is not ready, say so and use the backup below.
3. Have `docs/demo_labels/milk_best_before.png` and `rice_month_only.png` ready.
4. Take screenshots of each page now and keep them in a folder as backup.
**Backup if internet or Gemini fails:** show screenshots of a previous recipe result and say clearly that it is a saved screenshot.
Never describe a screenshot or sample record as live.

## Script (about 3 minutes)
**0:00 – Problem (20 s).** "Most of us forget what is in the fridge, and printed dates are easy to miss. Food gets wasted, and we buy things twice."

**0:20 – Smart Scan (50 s).** Open Smart Scan, upload `milk_best_before.png`. "This is real Tesseract OCR on our Flask server."
Point at the suggestions: name, category, the date and its keyword. "It found two dates: a best-before and a manufacture date.
It knows the manufacture date is not a deadline, and it never saves on its own." Change a field to show editing, press **Confirm and add to pantry**.

**1:10 – Pantry and Expiry Radar (45 s).** Show the new item in the Digital Pantry, filter by Urgent. Open Expiry Radar:
"Days between today and the printed date: passed, 0–2 urgent, 3–5 soon, more than 5 fresh. These are reminders, not safety checks.
We keep use-by and best-before separate because they mean different things." Show a reminder and dismiss it.

**1:55 – Recipe Rescue (40 s).** Click **Select items to use soon**, choose Vegetarian, **Suggest recipes**.
"Gemini is called from the server, the key never reaches the browser. Items past their date are excluded, and every result carries a not-a-safety-check notice."

**2:35 – Waste Tracker (25 s).** Mark a sample item consumed, open Waste Tracker. "We count only what you mark. We don't claim money
or carbon savings, because a consumed item is not proof that waste was prevented."

**3:00 – Close.** "ExpiryEye: scan it, track it, save it."

## Screenshot checklist
Dashboard · Pantry (with filter) · Smart Scan review step · Expiry Radar · Recipe Rescue results · Waste Tracker · Storage Assistant · a phone-width view of Dashboard and Pantry.
