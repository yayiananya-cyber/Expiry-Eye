"""ExpiryEye Flask API.

Routes live here; OCR, date parsing, expiry maths, analytics, AI and storage are
separate modules so each piece can be tested and explained on its own.
"""
import os
from datetime import date

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

load_dotenv()

import ai_recipes
import analytics
import expiry
import ocr
import sample_data
from auth import AuthError, auth_required, current_user_id
from database import get_store
from validators import (CATEGORIES, DATE_TYPES, STORAGE_OPTIONS, ValidationError,
                        validate_food_payload)


def create_app(store=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = ocr.MAX_BYTES + 512 * 1024
    app.store = store or get_store()
    allowed_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]

    # ----- CORS (browser calls from the Vite dev server / deployed frontend) -----
    @app.after_request
    def add_cors(resp):
        origin = request.headers.get("Origin")
        if origin and (origin in allowed_origins or "*" in allowed_origins):
            resp.headers["Access-Control-Allow-Origin"] = origin
            resp.headers["Vary"] = "Origin"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return resp

    # ----- error handling -----
    @app.errorhandler(ValidationError)
    def on_validation(e):
        return jsonify(error="Please fix the highlighted fields.", fields=e.fields), 400

    @app.errorhandler(AuthError)
    def on_auth(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(ocr.OCRError)
    def on_ocr(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(ai_recipes.RecipeError)
    def on_recipe(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Upload is too large. Maximum image size is 8 MB."), 413

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="Not found."), 404

    @app.errorhandler(405)
    def bad_method(_):
        return jsonify(error="Method not allowed."), 405

    @app.errorhandler(Exception)
    def on_unexpected(e):
        if isinstance(e, HTTPException):
            return jsonify(error=e.description), e.code
        app.logger.exception("Unhandled error")
        return jsonify(error="Something went wrong on the server. Please try again."), 500

    # ----- helpers -----
    def decorate(item):
        """Attach freshly computed expiry fields (never trust a stored status)."""
        return dict(item, **expiry.expiry_info(item.get("labelled_date")))

    def owned_item_or_404(item_id, user_id):
        item = app.store.get_item(item_id)
        # Same answer for "missing" and "someone else's" so record IDs cannot be probed.
        if not item or item.get("user_id") != user_id:
            return None
        return item

    def log_resolution(item, action):
        remaining = expiry.days_left(item["labelled_date"]) if item.get("labelled_date") else None
        app.store.add_log({
            "user_id": item["user_id"], "item_id": item["id"], "name": item["name"],
            "category": item.get("category", "Other"), "action": action,
            "quantity": item.get("quantity"), "unit": item.get("unit"),
            "days_left_at_action": remaining,
        })

    # ----- routes -----
    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok", storage_backend=app.store.name,
            auth_required=auth_required(), gemini_configured=bool(os.getenv("GEMINI_API_KEY")),
            today=date.today().isoformat(),
            options={"categories": CATEGORIES, "storage": STORAGE_OPTIONS, "date_types": DATE_TYPES,
                     "dietary": ai_recipes.DIETARY_OPTIONS},
        )

    @app.get("/api/food")
    def list_food():
        uid = current_user_id()
        status = request.args.get("status", "active")
        if status not in ("active", "consumed", "discarded", "all"):
            raise ValidationError({"status": "Use active, consumed, discarded or all."})
        items = [decorate(i) for i in app.store.list_items(uid)]
        if status != "all":
            items = [i for i in items if i.get("status") == status]
        items.sort(key=expiry.sort_key)
        return jsonify(items=items, count=len(items))

    @app.post("/api/food")
    def create_food():
        uid = current_user_id()
        clean = validate_food_payload(request.get_json(silent=True))
        clean.setdefault("status", "active")
        clean["user_id"] = uid                      # owner always comes from the session, never the body
        item = app.store.create_item(clean)
        if item["status"] in ("consumed", "discarded"):
            log_resolution(item, item["status"])
        return jsonify(item=decorate(item)), 201

    @app.put("/api/food/<item_id>")
    def update_food(item_id):
        uid = current_user_id()
        existing = owned_item_or_404(item_id, uid)
        if not existing:
            return jsonify(error="Item not found."), 404
        clean = validate_food_payload(request.get_json(silent=True), partial=True)
        if not clean:
            raise ValidationError({"body": "Send at least one field to update."})
        updated = app.store.update_item(item_id, clean)
        old, new = existing.get("status"), updated.get("status")
        if old != new:
            app.store.delete_logs_for_item(item_id)      # undo / change of mind -> no stale log
            if new in ("consumed", "discarded"):
                log_resolution(updated, new)
        return jsonify(item=decorate(updated))

    @app.delete("/api/food/<item_id>")
    def delete_food(item_id):
        uid = current_user_id()
        if not owned_item_or_404(item_id, uid):
            return jsonify(error="Item not found."), 404
        app.store.delete_item(item_id)
        return jsonify(deleted=item_id)

    @app.post("/api/scan")
    def scan():
        current_user_id()                            # must be signed in, but nothing is saved
        file = request.files.get("image")
        if not file or not file.filename:
            return jsonify(error="Choose an image to scan (form field 'image')."), 400
        return jsonify(ocr.scan_label(file.read(), file.filename))

    @app.get("/api/alerts")
    def alerts():
        uid = current_user_id()
        items = app.store.list_items(uid)
        found = expiry.build_alerts(items, app.store.dismissed_keys(uid))
        return jsonify(alerts=found, count=len(found))

    @app.post("/api/alerts/dismiss")
    def dismiss_alert():
        uid = current_user_id()
        body = request.get_json(silent=True) or {}
        key = str(body.get("key", ""))
        item_id = key.split(":")[0]
        if not key or not owned_item_or_404(item_id, uid):
            return jsonify(error="Alert not found."), 404
        app.store.dismiss(uid, item_id, key)
        return jsonify(dismissed=key)

    @app.post("/api/recipes")
    def recipes():
        uid = current_user_id()
        body = request.get_json(silent=True) or {}
        ids = body.get("item_ids")
        if not isinstance(ids, list) or not ids:
            return jsonify(error="Select at least one ingredient from your pantry."), 400
        diet = body.get("dietary") or []
        if not isinstance(diet, list) or any(d not in ai_recipes.DIETARY_OPTIONS for d in diet):
            raise ValidationError({"dietary": "Unknown dietary preference."})
        count = min(max(int(body.get("count", 3) or 3), 1), 5)

        chosen, excluded = [], []
        for item_id in ids:
            item = owned_item_or_404(str(item_id), uid)
            if not item or item.get("status") != "active":
                continue
            item = decorate(item)
            if item["expiry_key"] == "date_passed":
                excluded.append({"name": item["name"], "reason":
                                 "Labelled date has passed - not used in recipe ideas. Check it before using it."})
            else:
                chosen.append(item)
        if not chosen:
            return jsonify(error="None of the selected items can be used for recipe ideas.",
                           excluded=excluded), 400
        chosen.sort(key=expiry.sort_key)             # urgent / soonest first in the prompt
        result = ai_recipes.generate_recipes(chosen, diet, count)
        return jsonify(recipes=result, used=[c["name"] for c in chosen], excluded=excluded,
                       safety_notice=ai_recipes.SAFETY_NOTICE, model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))

    @app.get("/api/analytics")
    def get_analytics():
        uid = current_user_id()
        return jsonify(analytics.build_analytics(app.store.list_items(uid), app.store.list_logs(uid)))

    @app.post("/api/demo/seed")
    def seed_demo():
        uid = current_user_id()
        app.store.delete_samples(uid)                # re-seeding never duplicates
        return jsonify(added=sample_data.seed(app.store, uid)), 201

    @app.delete("/api/demo/seed")
    def clear_demo():
        uid = current_user_id()
        return jsonify(removed=app.store.delete_samples(uid))

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")),
                    debug=os.getenv("FLASK_DEBUG", "0") == "1")
