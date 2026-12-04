"""Expiry Radar logic (Project Guide section 7).

Status is computed from the *user-confirmed labelled date* every time the
inventory is requested - it is never read from a stored value.

These are product reminder categories, NOT food-safety classifications.
"""
from datetime import date, datetime

# Machine keys used by the API / frontend, with the human label shown in the UI.
STATUS_LABELS = {
    "date_passed": "Date passed",
    "urgent": "Urgent",
    "expiring_soon": "Expiring soon",
    "fresh": "Fresh",
    "no_date": "No date",
}

# Configurable thresholds (days remaining), as in the guide.
URGENT_MAX_DAYS = 2
SOON_MAX_DAYS = 5


def parse_iso_date(value):
    """Parse 'YYYY-MM-DD' into a date. Raises ValueError for anything else."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValueError("Date must be a string in YYYY-MM-DD format")
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def days_left(labelled_date, today=None):
    """Calendar days between today and the labelled date (negative if passed)."""
    today = today or date.today()
    return (parse_iso_date(labelled_date) - today).days


def get_expiry_status(labelled_date, today=None):
    """Return the status key for a labelled date (or 'no_date')."""
    if not labelled_date:
        return "no_date"
    remaining = days_left(labelled_date, today)
    if remaining < 0:
        return "date_passed"
    if remaining <= URGENT_MAX_DAYS:      # 0-2 days
        return "urgent"
    if remaining <= SOON_MAX_DAYS:        # 3-5 days
        return "expiring_soon"
    return "fresh"                        # more than 5 days


def expiry_info(labelled_date, today=None):
    """Computed fields attached to every item returned by the API."""
    key = get_expiry_status(labelled_date, today)
    return {
        "days_left": days_left(labelled_date, today) if labelled_date else None,
        "expiry_key": key,
        "expiry_status": STATUS_LABELS[key],
    }


def sort_key(item):
    """Items needing attention first: soonest date first, undated items last."""
    remaining = item.get("days_left")
    return (remaining is None, remaining if remaining is not None else 0, item.get("name", "").lower())


# ---------------------------------------------------------------------------
# In-app alerts (Project Guide 2.4)
# ---------------------------------------------------------------------------
DATE_TYPE_LABELS = {"use_by": "use-by", "best_before": "best-before", "other": "labelled"}


def alert_window(remaining):
    """Reminder window for a days-remaining value, or None if no alert is due yet."""
    if remaining < 0:
        return "date_passed"
    if remaining == 0:
        return "on_date"
    if remaining <= 2:
        return "two_days_before"
    return None


def build_alerts(items, dismissed_keys, today=None):
    """One alert per active item per reminder window; dismissed windows are skipped.

    The key includes the labelled date, so editing an item's date re-arms its alerts
    and the same item never produces two alerts for the same window.
    """
    alerts = []
    for item in items:
        if item.get("status") != "active" or not item.get("labelled_date"):
            continue
        remaining = days_left(item["labelled_date"], today)
        window = alert_window(remaining)
        if not window:
            continue
        key = f"{item['id']}:{item['labelled_date']}:{window}"
        if key in dismissed_keys:
            continue
        kind = DATE_TYPE_LABELS.get(item.get("date_type"), "labelled")
        if window == "date_passed":
            n = abs(remaining)
            msg = f"The {kind} date passed {n} day{'s' if n != 1 else ''} ago. Check this item before using it."
        elif window == "on_date":
            msg = f"The {kind} date is today."
        else:
            msg = f"The {kind} date is in {remaining} day{'s' if remaining != 1 else ''}."
        alerts.append({
            "key": key, "item_id": item["id"], "name": item["name"], "window": window,
            "days_left": remaining, "labelled_date": item["labelled_date"],
            "date_type": item.get("date_type", "other"),
            "severity": "medium" if window == "two_days_before" else "high",
            "message": msg,
        })
    alerts.sort(key=lambda a: (a["days_left"], a["name"].lower()))
    return alerts
