"""Smart Scan: real Tesseract OCR with light image preprocessing.

Pipeline: validate upload -> fix orientation -> build a few preprocessed variants
-> run pytesseract on each -> parse dates -> guess product name / category.
Nothing here saves data; the frontend must show the result for user review.
"""
import io
import re

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps, UnidentifiedImageError

from date_parser import find_dates, KEYWORDS

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP", "BMP"}
MAX_BYTES = 8 * 1024 * 1024
MAX_SIDE = 2600           # downscale huge phone photos to keep OCR fast
MIN_SIDE = 1400           # upscale small label crops for better recognition

# Simple keyword -> category map used only as a *suggestion*.
CATEGORY_HINTS = {
    "Dairy": ["milk", "yogurt", "yoghurt", "curd", "cheese", "butter", "cream", "paneer", "ghee", "dahi"],
    "Eggs": ["egg"],
    "Produce": ["fruit", "vegetable", "salad", "spinach", "tomato", "apple", "banana", "potato", "onion"],
    "Meat & Fish": ["chicken", "mutton", "beef", "pork", "fish", "prawn", "sausage", "ham", "bacon"],
    "Bakery": ["bread", "bun", "cake", "croissant", "bakery", "pav", "roll"],
    "Grains & Pasta": ["rice", "pasta", "noodle", "flour", "atta", "oats", "cereal", "wheat", "dal", "lentil"],
    "Canned & Packaged": ["canned", "tin", "soup", "beans", "tuna"],
    "Snacks": ["chips", "biscuit", "cookie", "cracker", "namkeen", "chocolate", "snack", "nuts"],
    "Beverages": ["juice", "tea", "coffee", "drink", "soda", "water", "squash"],
    "Sauces & Condiments": ["sauce", "ketchup", "mayonnaise", "mayo", "jam", "pickle", "spread", "vinegar", "mustard"],
    "Frozen": ["frozen", "ice cream"],
}


class OCRError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def load_image(data, filename=""):
    """Validate size/type and return an orientation-corrected RGB PIL image."""
    if not data:
        raise OCRError("The uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise OCRError(f"Image is too large. Maximum size is {MAX_BYTES // (1024 * 1024)} MB.", 413)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise OCRError("Unsupported file type. Upload a PNG, JPG, WEBP or BMP image.", 415)
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()                      # catches truncated / fake files
        img = Image.open(io.BytesIO(data))
        if img.format not in ALLOWED_FORMATS:
            raise OCRError("The file contents are not a supported image format.", 415)
        img = ImageOps.exif_transpose(img).convert("RGB")
    except OCRError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise OCRError("This file could not be read as an image.", 400)
    if min(img.size) < 40:
        raise OCRError("The image is too small to read.", 400)
    return img


def _resize(gray):
    h, w = gray.shape[:2]
    scale = 1.0
    if max(h, w) > MAX_SIDE:
        scale = MAX_SIDE / max(h, w)
    elif max(h, w) < MIN_SIDE:
        scale = min(3.0, MIN_SIDE / max(h, w))
    if scale != 1.0:
        gray = cv2.resize(gray, None, fx=scale, fy=scale,
                          interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    return gray


def preprocess_variants(img):
    """Return [(name, ndarray)] preprocessed versions of the image."""
    gray = _resize(cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY))
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adaptive = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 15)
    return [("grayscale", gray), ("otsu", otsu), ("adaptive", adaptive)]


def _run_tesseract(arr, psm):
    config = f"--oem 3 --psm {psm}"
    data = pytesseract.image_to_data(arr, lang="eng", config=config, output_type=pytesseract.Output.DICT)
    words, confs, lines = [], [], {}
    for i, txt in enumerate(data["text"]):
        txt = txt.strip()
        if not txt:
            continue
        try:
            conf = float(data["conf"][i])
        except ValueError:
            conf = -1
        if conf >= 0:
            confs.append(conf)
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(txt)
        words.append(txt)
    text = "\n".join(" ".join(v) for _, v in sorted(lines.items()))
    mean_conf = round(sum(confs) / len(confs), 1) if confs else 0.0
    return text, mean_conf


def guess_product_name(text):
    """Pick a plausible name line: mostly letters, not a date/keyword/boilerplate line."""
    skip = re.compile(r"\b(MRP|NET\s*W|WEIGHT|BATCH|LOT|FSSAI|BARCODE|PRICE|INGREDIENTS|STORE|"
                      r"NUTRITION|CALORIES|WWW|HTTP|CUSTOMER|CARE|ALLERGEN)\b", re.I)
    best, best_score = None, 0
    for line in text.split("\n")[:12]:
        line = re.sub(r"[^A-Za-z0-9&'\- ]", " ", line).strip()
        line = re.sub(r"\s+", " ", line)
        letters = sum(c.isalpha() for c in line)
        if len(line) < 3 or letters < 3 or letters / max(len(line), 1) < 0.7:
            continue
        up = line.upper()
        if skip.search(line) or any(rx.search(up) for rx, _, _ in KEYWORDS):
            continue
        score = letters + (6 if line.isupper() or line.istitle() else 0)
        if score > best_score:
            best, best_score = line, score
    return best.title() if best else None


def guess_category(text, name=None):
    hay = f"{name or ''} {text}".lower()
    for category, words in CATEGORY_HINTS.items():
        if any(re.search(rf"\b{re.escape(w)}", hay) for w in words):
            return category
    return None


def scan_label(data, filename=""):
    """Run OCR on an uploaded image and return *suggestions only*."""
    img = load_image(data, filename)
    runs = []
    try:
        for name, arr in preprocess_variants(img):
            for psm in (6, 11):
                text, conf = _run_tesseract(arr, psm)
                if text.strip():
                    runs.append({"variant": f"{name}/psm{psm}", "text": text, "confidence": conf})
        version = str(pytesseract.get_tesseract_version())
    except pytesseract.TesseractNotFoundError:
        raise OCRError("Tesseract OCR is not installed on the server. See the README setup steps.", 503)
    except pytesseract.TesseractError as exc:
        raise OCRError(f"OCR engine failed: {exc}", 500)

    if not runs:
        return {
            "text": "", "ocr_confidence": 0, "tesseract_version": version,
            "product_name": None, "category": None, "candidates": [], "suggested": None,
            "warnings": ["No readable text was found. Try a sharper, well-lit photo of the label, "
                         "or enter the details manually."],
            "saved": False,
        }

    best = max(runs, key=lambda r: r["confidence"] * min(len(r["text"]), 400))
    # Merge date candidates from every run, then re-rank.
    merged = {}
    for run in runs:
        report = find_dates(run["text"])
        for c in report["candidates"]:
            k = (c["date"], c["role"])
            if k not in merged or c["confidence"] > merged[k]["confidence"]:
                merged[k] = c
    # Build the final report from the merged candidates by re-running selection logic.
    combined_text = "\n".join(r["text"] for r in runs)
    final = find_dates(combined_text)
    cands = sorted(merged.values(), key=lambda c: -c["confidence"]) or final["candidates"]
    expiry = [c for c in cands if c["role"] == "expiry"]
    suggested = expiry[0] if expiry else None
    warnings = list(final["warnings"])
    if suggested and len({c["date"] for c in expiry}) > 1 and not any("Several" in w for w in warnings):
        warnings.append("Several expiry-type dates were found. Check which one applies.")
    if suggested and suggested.get("precision") == "month":
        warnings.append("Only a month and year are printed, so the end of that month was used. Adjust if needed.")
    if best["confidence"] < 60:
        warnings.append(f"OCR confidence is low ({best['confidence']}%). Check every field carefully.")

    name = guess_product_name(best["text"])
    category = guess_category(best["text"], name)
    return {
        "text": best["text"], "ocr_confidence": best["confidence"],
        "ocr_variant": best["variant"], "tesseract_version": version,
        "product_name": name, "category": category,
        "candidates": cands, "suggested": suggested,
        "warnings": list(dict.fromkeys(warnings)),
        "saved": False,   # OCR results are never saved automatically
    }
