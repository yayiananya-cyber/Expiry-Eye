# Testing report

Environment used to build and test: Linux, Python 3.12, Flask 3.1, Tesseract 5.3.4 (English), Pillow, OpenCV.
The build environment had **no internet access**, no Firebase project and no Gemini key.

## Executed and passing (30 automated tests + manual HTTP checks)
Command: `cd backend && python -m unittest discover -s tests -t . -v` → **Ran 30 tests, OK** (`docs/test_output.txt`).

| Journey | Result | How it was tested |
|---|---|---|
| Add, list, edit, delete an item | Pass | Flask test client |
| Data survives a "restart" | Pass | New app + store object on the same file; items still returned (local dev store) |
| Dates today / tomorrow / 2 days / 3 / 5 / 6 days / past / no date | Pass | Unit boundaries + API; today and tomorrow = Urgent, day 3 = Expiring soon, day 6 = Fresh |
| Invalid date, missing name, quantity ≤ 0, non-JSON body | Pass (400 with field errors) | API tests |
| Missing item | Pass (404) | API tests |
| Alerts: windows, no duplicates, dismissal | Pass | Unit + API tests |
| Consumed / discarded update analytics; undo removes the log | Pass | API test |
| **Real OCR** on generated label images | Pass | Tesseract through `/api/scan` and over HTTP with curl |
| OCR: several dates, month-only date, ambiguous day/month, no date | Pass | OCR + parser tests |
| OCR results are not saved automatically | Pass | Item count stays 0 after scan |
| Upload errors: no file, empty, not an image, wrong extension, > 8 MB | Pass (400/415/413) | API tests |
| Recipes: empty selection, missing key | Pass (400, 503) | API tests, no stub |
| Recipes: success, prompt content, HTTP 500/429/403, invalid JSON, timeout | Pass | **Gemini HTTP call replaced by a stub** - the real API was not called |
| Passed-date items kept out of recipe prompts | Pass | Stubbed Gemini test checks the prompt text |
| Another user's records are invisible and un-editable | Pass | Simulated second user id |
| Owner cannot be spoofed via request body | Pass | API test |
| Auth required → 401 without a token | Pass | API test |
| CORS preflight, health endpoint, sample-data seed/clear | Pass | curl against the running server |

## NOT executed (be upfront with judges)
- **Frontend build and run.** Vite, Recharts and Lucide could not be installed offline. The 17 source files were only syntax-checked
  with esbuild and their local imports/exports were checked statically. Run `npm install && npm run dev` and expect to fix small
  issues. Four Lucide icons (`AlertTriangle`, `BarChart3`, `CheckCircle2`, `Loader2`) use older names that newer Lucide versions
  keep as aliases; rename them if your installed version complains.
- **Mobile / responsive layout and screenshots.** CSS breakpoints are written (860 px and 520 px) but never viewed in a browser.
  No screenshots exist yet; take them from the running app (see DEMO_AND_PITCH.md).
- **Firestore.** `FirestoreStore` is written against firebase-admin but was never run (package not installed, no project).
  `firestore.rules` were not run in the emulator.
- **Firebase Authentication** end to end, and token verification with a real token.
- **Live Gemini.** The model name, response parsing and error mapping follow the public REST format but were not checked against the real service.
- **OCR on real photos.** Test images are synthetic, clean, horizontal text. Glare, curved packs, tiny print, rotated photos and
  non-English labels will be worse; that is why the review step exists.
- Docker build and any deployment.

## Known limitations
- Date formats handled: ISO, `DD/MM/YYYY`, `DD MMM YYYY`, `MMM YYYY`, `MM/YYYY`, two-digit years. Others are missed (shown as "no date found").
- Labels stating a shelf-life period ("6 months from manufacture") trigger a warning but are not calculated.
- Tesseract's English model only; no rotation correction beyond EXIF.
- Reminders are in-app only; the browser must be open to see them.
- Storage guidance is a short general set that still needs review against an official source.
