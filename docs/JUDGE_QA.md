# Likely judge questions

**Is the OCR real?** Yes. Pillow/OpenCV preprocess the image and `pytesseract` runs Tesseract on the Flask server. The scan page can show the raw OCR text and engine version. It is tested on synthetic labels; real photos are harder, which is why the user must confirm.

**What if OCR reads the wrong date?** The result is only a suggestion. Ambiguous day/month readings are flagged with the alternative offered, several dates are listed with the keyword each followed, and nothing is saved until the user confirms.

**How do you tell expiry from manufacture dates?** The parser links each date to the nearest keyword. EXP / USE BY / BEST BEFORE count as deadlines; MFG / PACKED ON / PKD do not. Dates with no keyword are listed but never auto-suggested.

**How is status calculated?** `days_left = labelled_date − today` on every request: below 0 passed, 0–2 urgent, 3–5 expiring soon, above 5 fresh. It is never stored, so it cannot go stale.

**Does "Fresh" mean the food is safe?** No. These are reminder groups based on the printed date only; storage, handling and contamination matter too. The UI says so and never calls food safe.

**Why store use-by vs best-before?** Use-by is safety-related; best-before is quality. The meaning changes how a user should read the date.

**How do you stop duplicate reminders?** Each reminder has a key `itemId:labelledDate:window`. One alert per item per window, dismissals are stored, and changing the date re-arms the alert.

**Why not push notifications?** In-app alerts are reliable inside a hackathon timeframe; browser push needs permission and may not fire when the site is closed. It is listed as a future enhancement.

**How is Gemini kept safe?** The key is in a server environment variable. The prompt forbids safety claims and spoiled-food ideas, expired items are excluded before the call, and the reply is validated. It is labelled as not a food-safety check.

**How do you protect user data?** Optional Firebase Auth. Flask verifies the ID token, takes `user_id` from it, and returns 404 for other users' records. Firestore rules block cross-user access for any direct client reads. Label images are processed in memory and not stored.

**What did you not finish or test?** (See TESTING_REPORT.md) Live Firestore, Auth and Gemini runs, browser/mobile testing and real-photo OCR accuracy. Be direct about this.

**Is the waste impact real?** It counts only items the user marked consumed or discarded. We do not claim money or carbon savings, and consumed does not prove waste was prevented.

**Why Flask + Tesseract instead of an ML model?** OCR and date logic are well served by Python libraries, and training a custom model in 48 hours would add risk with no benefit. Effort went into parsing, validation and the confirmation UX.

**What next?** Receipt scanning, barcode lookup, shared household pantries, user-set reminder schedules, reviewed storage data, multi-language OCR.
