"""Clearly labelled demo records (is_sample = true) with dates relative to today.

Used by POST /api/demo/seed so a demo or a screenshot always shows every status.
Sample records can be removed with DELETE /api/demo/seed.
"""
from datetime import date, datetime, timedelta, timezone

# name, category, qty, unit, days_offset(labelled), date_type, storage
ITEMS = [
    ("Milk (sample)", "Dairy", 1, "litre", 1, "use_by", "Refrigerated"),
    ("Curd (sample)", "Dairy", 500, "g", 0, "use_by", "Refrigerated"),
    ("Paneer (sample)", "Dairy", 200, "g", 2, "use_by", "Refrigerated"),
    ("Spinach (sample)", "Produce", 1, "bunch", 3, "other", "Refrigerated"),
    ("Brown bread (sample)", "Bakery", 1, "loaf", 4, "best_before", "Room temperature"),
    ("Eggs (sample)", "Eggs", 6, "item", 5, "best_before", "Refrigerated"),
    ("Tomato ketchup (sample)", "Sauces & Condiments", 1, "bottle", 60, "best_before", "Pantry"),
    ("Basmati rice (sample)", "Grains & Pasta", 2, "kg", 200, "best_before", "Pantry"),
    ("Chicken breast (sample)", "Meat & Fish", 500, "g", -1, "use_by", "Refrigerated"),
    ("Yoghurt cups (sample)", "Dairy", 4, "item", -3, "best_before", "Refrigerated"),
]

# category, action, days_ago, days_left_at_action (None = undated)
LOGS = [
    ("Dairy", "consumed", 2, 1, "Milk (sample)"), ("Produce", "consumed", 4, 2, "Tomatoes (sample)"),
    ("Bakery", "consumed", 9, 0, "Bread (sample)"), ("Dairy", "discarded", 10, -2, "Cream (sample)"),
    ("Produce", "consumed", 12, 3, "Spinach (sample)"), ("Eggs", "consumed", 16, 4, "Eggs (sample)"),
    ("Produce", "discarded", 18, -4, "Coriander (sample)"), ("Meat & Fish", "consumed", 23, 1, "Chicken (sample)"),
    ("Grains & Pasta", "consumed", 30, None, "Pasta (sample)"), ("Snacks", "discarded", 37, -10, "Biscuits (sample)"),
    ("Dairy", "consumed", 44, 2, "Paneer (sample)"),
]


def seed(store, user_id, today=None):
    today = today or date.today()
    for name, cat, qty, unit, offset, dtype, storage in ITEMS:
        store.create_item({
            "user_id": user_id, "name": name, "category": cat, "quantity": qty, "unit": unit,
            "purchase_date": (today - timedelta(days=3)).isoformat(),
            "labelled_date": (today + timedelta(days=offset)).isoformat(),
            "date_type": dtype, "storage": storage, "status": "active",
            "source": "manual", "is_sample": True,
        })
    for cat, action, ago, left, name in LOGS:
        when = datetime.now(timezone.utc) - timedelta(days=ago)
        store.add_log({
            "user_id": user_id, "item_id": f"sample-{name}", "name": name, "category": cat,
            "action": action, "days_left_at_action": left, "is_sample": True,
            "created_at": when.isoformat(timespec="seconds"),
        })
    return len(ITEMS)
