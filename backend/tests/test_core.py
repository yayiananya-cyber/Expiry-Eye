import os, sys, tempfile, unittest
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import expiry
from date_parser import find_dates
from validators import validate_food_payload, ValidationError
from analytics import build_analytics

TODAY = date(2026, 12, 4)


class ExpiryTests(unittest.TestCase):
    def status(self, offset):
        return expiry.get_expiry_status((TODAY + timedelta(days=offset)).isoformat(), TODAY)

    def test_boundaries(self):
        self.assertEqual(self.status(-1), "date_passed")
        self.assertEqual(self.status(0), "urgent")      # today
        self.assertEqual(self.status(1), "urgent")      # tomorrow
        self.assertEqual(self.status(2), "urgent")
        self.assertEqual(self.status(3), "expiring_soon")
        self.assertEqual(self.status(5), "expiring_soon")
        self.assertEqual(self.status(6), "fresh")
        self.assertEqual(self.status(400), "fresh")

    def test_no_date_and_bad_date(self):
        self.assertEqual(expiry.get_expiry_status(None, TODAY), "no_date")
        with self.assertRaises(ValueError):
            expiry.get_expiry_status("2026-13-40", TODAY)

    def test_sort_puts_earliest_first(self):
        items = [{"name": "b", "days_left": 9}, {"name": "a", "days_left": None},
                 {"name": "c", "days_left": -2}, {"name": "d", "days_left": 1}]
        self.assertEqual([i["name"] for i in sorted(items, key=expiry.sort_key)], ["c", "d", "b", "a"])

    def test_alert_windows_and_dedupe(self):
        mk = lambda i, off, **k: {**dict(id=i, name=i, status="active", date_type="use_by",
                                         labelled_date=(TODAY + timedelta(days=off)).isoformat()), **k}
        items = [mk("a", 2), mk("b", 0), mk("c", -1), mk("d", 3), mk("e", 1, status="consumed")]
        found = expiry.build_alerts(items, set(), TODAY)
        self.assertEqual({a["item_id"] for a in found}, {"a", "b", "c"})
        self.assertEqual(len(found), 3)
        dismissed = {found[0]["key"]}
        self.assertEqual(len(expiry.build_alerts(items, dismissed, TODAY)), 2)


class DateParserTests(unittest.TestCase):
    def test_keyword_association(self):
        r = find_dates("BEST BEFORE: 12 DEC 2026\nMFG 01 NOV 2026")
        self.assertEqual(r["suggested"]["date"], "2026-12-12")
        self.assertEqual(r["suggested"]["date_type"], "best_before")
        self.assertEqual({c["role"] for c in r["candidates"]}, {"expiry", "manufacture"})

    def test_no_date(self):
        r = find_dates("Just some words")
        self.assertIsNone(r["suggested"]); self.assertTrue(r["warnings"])

    def test_multiple_expiry_dates_warn(self):
        r = find_dates("USE BY 05/12/2026 EXP 20/12/2026")
        self.assertTrue(any("Several" in w for w in r["warnings"]))

    def test_ambiguity_and_unambiguous(self):
        self.assertTrue(find_dates("EXP 03/04/2026")["suggested"]["ambiguous"])
        self.assertFalse(find_dates("EXP 25/04/2026")["suggested"]["ambiguous"])

    def test_invalid_calendar_date_ignored(self):
        self.assertEqual(find_dates("EXP 31/02/2026")["candidates"], [])

    def test_unlabelled_date_not_suggested(self):
        r = find_dates("12/12/2027")
        self.assertIsNone(r["suggested"]); self.assertEqual(len(r["candidates"]), 1)

    def test_shelf_life_warning(self):
        self.assertTrue(any("shelf-life" in w for w in find_dates("BEST BEFORE 6 MONTHS FROM MANUFACTURE")["warnings"]))


class ValidatorTests(unittest.TestCase):
    def test_valid(self):
        out = validate_food_payload({"name": " Milk ", "quantity": "2", "labelled_date": "2026-12-10"})
        self.assertEqual(out["name"], "Milk"); self.assertEqual(out["quantity"], 2)

    def test_rejects_missing_name_and_bad_date(self):
        with self.assertRaises(ValidationError) as c:
            validate_food_payload({"name": "", "labelled_date": "10-12-2026", "quantity": 0})
        self.assertEqual(set(c.exception.fields), {"name", "labelled_date", "quantity"})

    def test_partial_only_checks_supplied(self):
        self.assertEqual(validate_food_payload({"quantity": 3}, partial=True), {"quantity": 3})


class AnalyticsTests(unittest.TestCase):
    def test_counts(self):
        iso = TODAY.isoformat() + "T10:00:00+00:00"
        logs = [dict(action="consumed", category="Dairy", days_left_at_action=2, created_at=iso),
                dict(action="consumed", category="Dairy", days_left_at_action=-1, created_at=iso),
                dict(action="discarded", category="Produce", days_left_at_action=-3, created_at=iso)]
        items = [dict(status="active", category="Dairy", labelled_date=(TODAY + timedelta(days=1)).isoformat())]
        a = build_analytics(items, logs, TODAY)
        self.assertEqual(a["waste"]["consumed_before_labelled_date"], 1)
        self.assertEqual(a["waste"]["discarded"], 1)
        self.assertEqual(a["inventory"]["urgent"], 1)
        self.assertEqual(a["weekly_trend"][-1]["consumed"], 2)
        self.assertNotIn("saved_money", str(a))

if __name__ == "__main__":
    unittest.main()
