"""Find printed dates in OCR text and tie them to label keywords.

Design rules (Project Guide 2.1 / 15):
  * OCR output is a *suggestion*. We keep uncertainty (ambiguous day/month order,
    month-only dates, two-digit years, several candidate dates) and report it.
  * We never invent a date. If nothing reliable is found, `suggested` is None.
"""
import calendar
import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
_MON = "JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|SEPT|OCT|NOV|DEC"
_MON_FULL = (r"(?:JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUNE?|JULY?|AUG(?:UST)?|"
             r"SEP(?:T(?:EMBER)?)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)")
_SEP = r"[\s./\-,]*"

# Order matters: longer / more specific patterns first. Matched spans are masked.
DATE_PATTERNS = [
    ("iso", re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")),
    ("dmy_text", re.compile(rf"(?<!\d)(\d{{1,2}}){_SEP}({_MON_FULL}){_SEP}(\d{{4}}|\d{{2}})(?!\d)")),
    ("dmy_num", re.compile(r"(?<!\d)(\d{1,2})[\s./\-](\d{1,2})[\s./\-](\d{4}|\d{2})(?!\d)")),
    ("my_text", re.compile(rf"(?<![A-Z])({_MON_FULL}){_SEP}(\d{{4}})(?!\d)")),
    ("my_num", re.compile(r"(?<!\d)(\d{1,2})[/\-.](\d{4})(?!\d)")),
]

# (regex, date_type, role). role 'expiry' = a date the user may track; 'manufacture' = not a deadline.
KEYWORDS = [
    (re.compile(r"USE[\s\-]*BY|USE[\s\-]*BEFORE|USE[\s\-]*WITHIN"), "use_by", "expiry"),
    (re.compile(r"BEST[\s\-]*BEFORE|BEST[\s\-]*BY|BEST[\s\-]*IF[\s\-]*USED[\s\-]*BY|\bBBE?\b|\bB\.B\.?"), "best_before", "expiry"),
    (re.compile(r"\bEXP(?:IRY|IRES|IRATION)?\b\.?(?:\s*DATE)?|\bEXPD\b"), "other", "expiry"),
    (re.compile(r"\bMFG\b|\bMFD\b|\bMANUFACTUR\w*|\bPKD\b|\bPACKED(?:\s*ON)?\b|\bPACKAGED(?:\s*ON)?\b|\bPROD(?:UCTION)?\b"), "other", "manufacture"),
]
SHELF_LIFE_RE = re.compile(r"(\d{1,3})\s*(DAYS?|WEEKS?|MONTHS?|YEARS?)\s*(?:FROM|OF|AFTER)\b")


def _last_day(year, month):
    return calendar.monthrange(year, month)[1]


def _year(token):
    y = int(token)
    return (2000 + y) if y < 100 else y


def _build(kind, g, dayfirst=True):
    """Turn regex groups into (date, notes, ambiguous, alt_date, precision) or None."""
    notes, ambiguous, alt, precision = [], False, None, "day"
    try:
        if kind == "iso":
            d = date(int(g[0]), int(g[1]), int(g[2]))
        elif kind == "dmy_text":
            month = MONTHS[g[1][:3]]
            if len(g[2]) == 2:
                notes.append("Two-digit year read as 20" + g[2])
            d = date(_year(g[2]), month, int(g[0]))
        elif kind == "dmy_num":
            a, b = int(g[0]), int(g[1])
            if len(g[2]) == 2:
                notes.append("Two-digit year read as 20" + g[2])
            y = _year(g[2])
            if a > 12 and b <= 12:
                d = date(y, b, a)
            elif b > 12 and a <= 12:
                d = date(y, a, b)
                notes.append("Read as month/day because the second number is above 12")
            elif a <= 12 and b <= 12:
                first, second = (a, b) if dayfirst else (b, a)
                d = date(y, second, first)
                if a != b:
                    ambiguous = True
                    alt = date(y, first, second)
                    notes.append("Day/month order is unclear - please check")
            else:
                return None
        elif kind == "my_text":
            month, y = MONTHS[g[0][:3]], int(g[1])
            d = date(y, month, _last_day(y, month))
            precision = "month"
            notes.append("Only month and year printed - end of month used")
        elif kind == "my_num":
            month, y = int(g[0]), int(g[1])
            if not 1 <= month <= 12:
                return None
            d = date(y, month, _last_day(y, month))
            precision = "month"
            notes.append("Only month and year printed - end of month used")
        else:
            return None
    except (ValueError, KeyError):
        return None
    if not (2000 <= d.year <= 2100):
        return None
    return d, notes, ambiguous, alt, precision


def _find_keyword(text, start, end):
    """Look for a label keyword just before (same/previous line) or just after a date."""
    before = text[max(0, start - 45):start]
    # Keep only the current line plus the end of the previous one.
    lines = before.split("\n")
    window = " ".join(lines[-2:]) if len(lines) > 1 else before
    best = None
    for rx, dtype, role in KEYWORDS:
        for m in rx.finditer(window):
            gap = len(window) - m.end()
            if best is None or gap < best[0]:
                best = (gap, dtype, role, m.group(0).strip())
    if best and best[0] <= 25:
        return best[1:], 0.35
    after = text[end:end + 14].split("\n")[0]
    for rx, dtype, role in KEYWORDS:
        m = rx.search(after)
        if m:
            return (dtype, role, m.group(0).strip()), 0.2
    return None, 0.0


def find_dates(text, dayfirst=True):
    """Return a structured report of every plausible date in `text`."""
    clean = (text or "").upper().replace("|", "1").replace("\r", "")
    masked = clean
    raw_hits = []
    for kind, rx in DATE_PATTERNS:
        for m in rx.finditer(masked):
            built = _build(kind, m.groups(), dayfirst)
            if built:
                raw_hits.append((m.start(), m.end(), m.group(0), built))
            # mask so shorter patterns cannot re-match the same characters
            masked = masked[:m.start()] + "#" * (m.end() - m.start()) + masked[m.end():]

    candidates = []
    for start, end, raw, (d, notes, ambiguous, alt, precision) in sorted(raw_hits):
        kw, bonus = _find_keyword(clean, start, end)
        conf = 0.45 + bonus
        if ambiguous:
            conf -= 0.2
        if precision == "month":
            conf -= 0.1
        if notes and not ambiguous and precision == "day":
            conf -= 0.05
        cand = {
            "date": d.isoformat(), "raw": " ".join(raw.split()),
            "keyword": kw[2] if kw else None,
            "date_type": kw[0] if kw else "other",
            "role": kw[1] if kw else "unlabelled",
            "confidence": round(max(0.05, min(conf, 0.95)), 2),
            "ambiguous": ambiguous,
            "alternative_date": alt.isoformat() if alt else None,
            "precision": precision, "notes": notes,
        }
        candidates.append(cand)

    # Collapse duplicates (same date + role) keeping the most confident.
    unique = {}
    for c in candidates:
        k = (c["date"], c["role"])
        if k not in unique or c["confidence"] > unique[k]["confidence"]:
            unique[k] = c
    candidates = sorted(unique.values(), key=lambda c: -c["confidence"])

    warnings = []
    expiry = [c for c in candidates if c["role"] == "expiry"]
    suggested = None
    if not candidates:
        warnings.append("No date was found in the image. Enter the date manually.")
    elif expiry:
        suggested = expiry[0]
        if len({c["date"] for c in expiry}) > 1:
            warnings.append("Several expiry-type dates were found. Check which one applies.")
    else:
        warnings.append("Dates were found, but none follows an EXP / USE BY / BEST BEFORE keyword. "
                        "Pick the right one yourself.")
    if suggested and suggested["ambiguous"]:
        warnings.append("The suggested date could be read two ways (day/month order). Check it.")
    if SHELF_LIFE_RE.search(clean):
        warnings.append("The label mentions a shelf-life period (for example '6 months from "
                        "manufacture'). Work out the date yourself - it is not a printed date.")
    return {"candidates": candidates, "suggested": suggested, "warnings": warnings}
