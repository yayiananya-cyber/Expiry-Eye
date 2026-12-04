"""Waste Tracker + dashboard summaries, computed from real records only.

Honesty rules (Project Guide 2.6): "consumed" is NOT counted as proof that waste was
prevented, and no money / carbon figures are produced.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from expiry import expiry_info


def _log_date(log):
    try:
        return datetime.fromisoformat(str(log["created_at"]).replace("Z", "+00:00")).date()
    except (KeyError, ValueError):
        return None


def _week_start(d):
    return d - timedelta(days=d.weekday())


def build_analytics(items, logs, today=None, weeks=8):
    today = today or date.today()
    active = [i for i in items if i.get("status") == "active"]
    counts = Counter(expiry_info(i.get("labelled_date"), today)["expiry_key"] for i in active)

    consumed = [l for l in logs if l["action"] == "consumed"]
    discarded = [l for l in logs if l["action"] == "discarded"]
    before = [l for l in consumed if l.get("days_left_at_action") is not None and l["days_left_at_action"] >= 0]
    after = [l for l in consumed if l.get("days_left_at_action") is not None and l["days_left_at_action"] < 0]
    undated = [l for l in consumed if l.get("days_left_at_action") is None]

    by_cat = defaultdict(lambda: {"consumed": 0, "discarded": 0, "active": 0})
    for l in logs:
        by_cat[l.get("category") or "Other"][l["action"]] += 1
    for i in active:
        by_cat[i.get("category") or "Other"]["active"] += 1

    this_week = _week_start(today)
    starts = [this_week - timedelta(weeks=w) for w in range(weeks - 1, -1, -1)]
    trend = {s: {"consumed": 0, "discarded": 0} for s in starts}
    for l in logs:
        d = _log_date(l)
        if d and _week_start(d) in trend:
            trend[_week_start(d)][l["action"]] += 1

    resolved = len(consumed) + len(discarded)
    return {
        "inventory": {
            "total_active": len(active),
            "fresh": counts["fresh"], "expiring_soon": counts["expiring_soon"],
            "urgent": counts["urgent"], "date_passed": counts["date_passed"],
            "no_date": counts["no_date"],
        },
        "waste": {
            "consumed": len(consumed), "discarded": len(discarded),
            "consumed_before_labelled_date": len(before),
            "consumed_after_labelled_date": len(after),
            "consumed_without_date": len(undated),
            "discarded_share": round(len(discarded) / resolved * 100) if resolved else None,
        },
        "by_category": [{"category": c, **v} for c, v in sorted(by_cat.items())],
        "weekly_trend": [{"week_start": s.isoformat(), "label": s.strftime("%d %b"), **v}
                         for s, v in trend.items()],
        "notes": [
            "Counts come from items you marked consumed or discarded in ExpiryEye.",
            "An item marked consumed is not proof that food waste was prevented.",
            "No cost or environmental savings are estimated.",
        ],
    }
