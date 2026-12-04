"""Request validation. Every API write goes through here (Project Guide section 8)."""
from expiry import parse_iso_date

CATEGORIES = [
    "Dairy", "Eggs", "Produce", "Meat & Fish", "Bakery", "Grains & Pasta",
    "Canned & Packaged", "Snacks", "Beverages", "Sauces & Condiments",
    "Frozen", "Other",
]
STORAGE_OPTIONS = ["Refrigerated", "Frozen", "Pantry", "Room temperature"]
DATE_TYPES = ["use_by", "best_before", "other"]
STATUSES = ["active", "consumed", "discarded"]
SOURCES = ["manual", "ocr_confirmed"]


class ValidationError(Exception):
    def __init__(self, fields):
        super().__init__("Invalid request")
        self.fields = fields


def _date_field(data, key, errors, out):
    raw = data.get(key)
    if raw in (None, ""):
        out[key] = None
        return
    try:
        parsed = parse_iso_date(raw)
        if not (2000 <= parsed.year <= 2100):
            raise ValueError
        out[key] = parsed.isoformat()
    except (ValueError, TypeError):
        errors[key] = "Use a real date in YYYY-MM-DD format."


def validate_food_payload(data, partial=False):
    """Return a cleaned dict of food fields or raise ValidationError.

    partial=True is used for PUT: only supplied keys are validated/returned.
    """
    if not isinstance(data, dict):
        raise ValidationError({"body": "Send a JSON object."})
    errors, out = {}, {}

    def present(k):
        return (not partial) or (k in data)

    if present("name"):
        name = str(data.get("name") or "").strip()
        if not name:
            errors["name"] = "Product name is required."
        elif len(name) > 80:
            errors["name"] = "Keep the name under 80 characters."
        else:
            out["name"] = name

    if present("category"):
        cat = data.get("category") or "Other"
        if cat not in CATEGORIES:
            errors["category"] = f"Choose one of: {', '.join(CATEGORIES)}."
        else:
            out["category"] = cat

    if present("quantity"):
        try:
            qty = float(data.get("quantity", 1))
            if not (0 < qty <= 10000):
                raise ValueError
            out["quantity"] = int(qty) if qty == int(qty) else round(qty, 2)
        except (ValueError, TypeError):
            errors["quantity"] = "Quantity must be a number greater than 0."

    if present("unit"):
        unit = str(data.get("unit") or "item").strip()
        if len(unit) > 20:
            errors["unit"] = "Keep the unit under 20 characters."
        else:
            out["unit"] = unit or "item"

    for key in ("purchase_date", "labelled_date"):
        if present(key):
            _date_field(data, key, errors, out)

    if present("date_type"):
        dt = data.get("date_type") or "other"
        if dt not in DATE_TYPES:
            errors["date_type"] = f"Use one of: {', '.join(DATE_TYPES)}."
        else:
            out["date_type"] = dt

    if present("storage"):
        st = data.get("storage") or "Pantry"
        if st not in STORAGE_OPTIONS:
            errors["storage"] = f"Choose one of: {', '.join(STORAGE_OPTIONS)}."
        else:
            out["storage"] = st

    if present("status"):
        s = data.get("status") or "active"
        if s not in STATUSES:
            errors["status"] = f"Use one of: {', '.join(STATUSES)}."
        else:
            out["status"] = s

    if present("source"):
        src = data.get("source") or "manual"
        if src not in SOURCES:
            errors["source"] = f"Use one of: {', '.join(SOURCES)}."
        else:
            out["source"] = src

    if errors:
        raise ValidationError(errors)
    return out
