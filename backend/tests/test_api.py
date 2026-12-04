"""End-to-end API tests against the Flask app using the local JSON store and real OCR.

External services (Gemini) are NOT called: the HTTP layer is patched with a stub, and
the tests say so. Firestore is not exercised here (needs real credentials).
"""
import io, json, os, sys, tempfile, unittest
from datetime import date, timedelta
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import ai_recipes, app as app_module
from database import LocalJsonStore
from tests.make_labels import label, to_bytes

D = lambda n: (date.today() + timedelta(days=n)).isoformat()


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ["AUTH_REQUIRED"] = "false"
        self.app = app_module.create_app(LocalJsonStore(os.path.join(self.tmp.name, "s.json")))
        self.c = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, **kw):
        body = {"name": "Milk", "category": "Dairy", "quantity": 1, "unit": "litre",
                "labelled_date": D(1), "date_type": "use_by", "storage": "Refrigerated"}
        body.update(kw)
        return self.c.post("/api/food", json=body)

    # ---- CRUD + persistence
    def test_crud_and_persistence(self):
        r = self.add(); self.assertEqual(r.status_code, 201)
        item = r.json["item"]; self.assertEqual(item["expiry_key"], "urgent"); self.assertEqual(item["days_left"], 1)
        # a brand-new store object on the same file == "after refresh / restart"
        again = app_module.create_app(LocalJsonStore(self.app.store.path)).test_client()
        self.assertEqual(len(again.get("/api/food").json["items"]), 1)
        r = self.c.put(f"/api/food/{item['id']}", json={"quantity": 3, "labelled_date": D(10)})
        self.assertEqual(r.json["item"]["quantity"], 3); self.assertEqual(r.json["item"]["expiry_key"], "fresh")
        self.assertEqual(self.c.delete(f"/api/food/{item['id']}").status_code, 200)
        self.assertEqual(self.c.get("/api/food").json["count"], 0)
        self.assertEqual(self.c.delete(f"/api/food/{item['id']}").status_code, 404)

    def test_validation_errors(self):
        self.assertEqual(self.add(name="").status_code, 400)
        self.assertEqual(self.add(labelled_date="31/12/2026").status_code, 400)
        self.assertEqual(self.add(quantity=-1).status_code, 400)
        self.assertEqual(self.c.post("/api/food", data="nope", content_type="text/plain").status_code, 400)
        self.assertEqual(self.c.put("/api/food/missing", json={"quantity": 2}).status_code, 404)

    def test_statuses_today_tomorrow_future_past(self):
        for off in (-2, 0, 1, 4, 30):
            self.add(name=f"i{off}", labelled_date=D(off))
        keys = {i["name"]: i["expiry_key"] for i in self.c.get("/api/food").json["items"]}
        self.assertEqual(keys, {"i-2": "date_passed", "i0": "urgent", "i1": "urgent", "i4": "expiring_soon", "i30": "fresh"})
        names = [i["name"] for i in self.c.get("/api/food").json["items"]]
        self.assertEqual(names[0], "i-2")   # soonest/overdue first

    # ---- ownership
    def test_user_cannot_touch_other_users_items(self):
        item = self.add().json["item"]
        # simulate a second signed-in user by switching the resolved uid
        with mock.patch.object(app_module, "current_user_id", return_value="someone_else"):
            self.assertEqual(self.c.get("/api/food").json["count"], 0)
            self.assertEqual(self.c.put(f"/api/food/{item['id']}", json={"quantity": 9}).status_code, 404)
            self.assertEqual(self.c.delete(f"/api/food/{item['id']}").status_code, 404)
            self.assertEqual(self.c.post("/api/recipes", json={"item_ids": [item["id"]]}).status_code, 400)
        self.assertEqual(self.c.get("/api/food").json["count"], 1)

    def test_owner_cannot_be_spoofed_via_body(self):
        item = self.add(user_id="attacker").json["item"]
        self.assertEqual(item["user_id"], "demo_user")

    def test_auth_required_rejects_missing_token(self):
        os.environ["AUTH_REQUIRED"] = "true"
        try:
            self.assertEqual(self.c.get("/api/food").status_code, 401)
        finally:
            os.environ["AUTH_REQUIRED"] = "false"

    # ---- alerts
    def test_alerts_dedupe_and_dismiss(self):
        self.add(name="a", labelled_date=D(2)); self.add(name="b", labelled_date=D(0)); self.add(name="c", labelled_date=D(9))
        alerts = self.c.get("/api/alerts").json["alerts"]
        self.assertEqual([a["name"] for a in alerts], ["b", "a"])
        self.assertEqual(self.c.get("/api/alerts").json["count"], 2)          # idempotent
        self.assertEqual(self.c.post("/api/alerts/dismiss", json={"key": alerts[0]["key"]}).status_code, 200)
        self.assertEqual(self.c.get("/api/alerts").json["count"], 1)

    # ---- analytics
    def test_consumed_and_discarded_update_analytics(self):
        a = self.add(name="a", labelled_date=D(2)).json["item"]
        b = self.add(name="b", labelled_date=D(-1), category="Produce").json["item"]
        self.c.put(f"/api/food/{a['id']}", json={"status": "consumed"})
        self.c.put(f"/api/food/{b['id']}", json={"status": "discarded"})
        w = self.c.get("/api/analytics").json["waste"]
        self.assertEqual((w["consumed"], w["discarded"], w["consumed_before_labelled_date"]), (1, 1, 1))
        self.c.put(f"/api/food/{a['id']}", json={"status": "active"})          # undo
        self.assertEqual(self.c.get("/api/analytics").json["waste"]["consumed"], 0)

    def test_demo_seed_is_labelled_and_idempotent(self):
        self.assertEqual(self.c.post("/api/demo/seed").status_code, 201)
        self.c.post("/api/demo/seed")
        items = self.c.get("/api/food").json["items"]
        self.assertEqual(len(items), 10); self.assertTrue(all(i["is_sample"] for i in items))
        self.assertEqual({i["expiry_key"] for i in items}, {"date_passed", "urgent", "expiring_soon", "fresh"})
        self.assertEqual(self.c.delete("/api/demo/seed").json["removed"], 10)

    # ---- OCR (real Tesseract)
    def scan(self, data, name="label.png"):
        return self.c.post("/api/scan", data={"image": (io.BytesIO(data), name)}, content_type="multipart/form-data")

    def test_scan_real_ocr_extracts_and_does_not_save(self):
        img = label(["FARM FRESH MILK", "USE BY: 20 DEC 2026", "MFG: 01 NOV 2026"])
        r = self.scan(to_bytes(img)); self.assertEqual(r.status_code, 200)
        j = r.json
        self.assertEqual(j["suggested"]["date"], "2026-12-20"); self.assertEqual(j["suggested"]["date_type"], "use_by")
        self.assertEqual(j["category"], "Dairy"); self.assertFalse(j["saved"])
        self.assertEqual(self.c.get("/api/food").json["count"], 0)            # never auto-saved

    def test_scan_multiple_dates_and_no_date(self):
        r = self.scan(to_bytes(label(["JUICE", "BEST BEFORE 10 JAN 2027", "USE BY 12 DEC 2026"]))).json
        self.assertGreaterEqual(len(r["candidates"]), 2)
        r = self.scan(to_bytes(label(["WHOLE WHEAT BREAD", "Baked fresh daily"]))).json
        self.assertIsNone(r["suggested"]); self.assertTrue(r["warnings"])

    def test_scan_rejects_bad_uploads(self):
        self.assertEqual(self.c.post("/api/scan", data={}, content_type="multipart/form-data").status_code, 400)
        self.assertEqual(self.scan(b"hello world", "x.png").status_code, 400)           # not an image
        self.assertEqual(self.scan(b"x", "notes.txt").status_code, 415)                 # wrong type
        self.assertEqual(self.scan(b"", "empty.png").status_code, 400)
        self.assertEqual(self.scan(b"\x00" * (9 * 1024 * 1024), "big.png").status_code, 413)

    # ---- recipes (Gemini HTTP stubbed)
    def test_recipes_error_paths(self):
        self.assertEqual(self.c.post("/api/recipes", json={"item_ids": []}).status_code, 400)       # empty
        item = self.add().json["item"]
        r = self.c.post("/api/recipes", json={"item_ids": [item["id"]]})
        self.assertEqual(r.status_code, 503); self.assertIn("GEMINI_API_KEY", r.json["error"])      # no key

    def test_recipes_with_stubbed_gemini(self):
        os.environ["GEMINI_API_KEY"] = "test-key"
        ok = mock.Mock(status_code=200, json=lambda: {"candidates": [{"content": {"parts": [{"text": json.dumps(
            {"recipes": [{"name": "Masala Omelette", "cooking_time_minutes": 10, "required_ingredients": ["Eggs"],
                          "additional_ingredients": ["Chilli"], "steps": ["Beat eggs", "Cook"]}]})}]}}]})
        try:
            fresh = self.add(name="Eggs", labelled_date=D(1)).json["item"]
            old = self.add(name="Old curd", labelled_date=D(-2)).json["item"]
            with mock.patch("ai_recipes.requests.post", return_value=ok) as post:
                r = self.c.post("/api/recipes", json={"item_ids": [fresh["id"], old["id"]], "dietary": ["Vegetarian"]})
            self.assertEqual(r.status_code, 200); self.assertEqual(r.json["recipes"][0]["name"], "Masala Omelette")
            self.assertEqual(r.json["excluded"][0]["name"], "Old curd")        # passed-date items never sent
            prompt = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
            self.assertNotIn("Old curd", prompt); self.assertIn("USE FIRST", prompt)
            self.assertNotIn("test-key", prompt)
            for status, expected in ((500, 502), (429, 429), (403, 502)):
                with mock.patch("ai_recipes.requests.post", return_value=mock.Mock(status_code=status)):
                    self.assertEqual(self.c.post("/api/recipes", json={"item_ids": [fresh["id"]]}).status_code, expected)
            with mock.patch("ai_recipes.requests.post", return_value=mock.Mock(status_code=200, json=lambda: {"candidates": [{"content": {"parts": [{"text": "not json"}]}}]})):
                self.assertEqual(self.c.post("/api/recipes", json={"item_ids": [fresh["id"]]}).status_code, 502)
            with mock.patch("ai_recipes.requests.post", side_effect=ai_recipes.requests.Timeout):
                self.assertEqual(self.c.post("/api/recipes", json={"item_ids": [fresh["id"]]}).status_code, 504)
        finally:
            os.environ.pop("GEMINI_API_KEY", None)

    def test_health_reports_backend(self):
        h = self.c.get("/api/health").json
        self.assertEqual(h["storage_backend"], "local_json"); self.assertFalse(h["gemini_configured"])

if __name__ == "__main__":
    unittest.main()
