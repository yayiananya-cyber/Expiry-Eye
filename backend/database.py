"""Data access layer.

Two interchangeable stores share one interface:
  * FirestoreStore  - the real database (Firebase Firestore via firebase-admin).
  * LocalJsonStore  - a JSON-file store for development when Firebase credentials
                      are not configured yet. It is NOT silent: /api/health reports
                      which backend is active and the UI shows a banner.

STORE_BACKEND=auto (default) uses Firestore when credentials are present, else local.
STORE_BACKEND=firestore never falls back - it fails loudly if Firestore is unavailable.
Collections: food_items, waste_logs, notifications.
"""
import json
import os
import threading
import uuid
from datetime import datetime, timezone

FOOD, LOGS, NOTIFS = "food_items", "waste_logs", "notifications"


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class LocalJsonStore:
    name = "local_json"

    def __init__(self, path=None):
        self.path = path or os.path.join(os.path.dirname(__file__), ".local_data", "store.json")
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            self._write({FOOD: {}, LOGS: {}, NOTIFS: {}})

    def _read(self):
        with open(self.path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write(self, data):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, self.path)

    # ---- food items
    def list_items(self, user_id):
        with self._lock:
            return [dict(v, id=k) for k, v in self._read()[FOOD].items() if v["user_id"] == user_id]

    def get_item(self, item_id):
        with self._lock:
            v = self._read()[FOOD].get(item_id)
            return dict(v, id=item_id) if v else None

    def create_item(self, data):
        with self._lock:
            db = self._read()
            item_id = uuid.uuid4().hex[:20]
            now = _now_iso()
            db[FOOD][item_id] = dict(data, created_at=now, updated_at=now)
            self._write(db)
            return dict(db[FOOD][item_id], id=item_id)

    def update_item(self, item_id, fields):
        with self._lock:
            db = self._read()
            if item_id not in db[FOOD]:
                return None
            db[FOOD][item_id].update(fields, updated_at=_now_iso())
            self._write(db)
            return dict(db[FOOD][item_id], id=item_id)

    def delete_item(self, item_id):
        with self._lock:
            db = self._read()
            existed = db[FOOD].pop(item_id, None) is not None
            db[LOGS] = {k: v for k, v in db[LOGS].items() if v["item_id"] != item_id}
            db[NOTIFS] = {k: v for k, v in db[NOTIFS].items() if v["item_id"] != item_id}
            self._write(db)
            return existed

    # ---- waste logs
    def add_log(self, entry):
        with self._lock:
            db = self._read()
            log_id = uuid.uuid4().hex[:20]
            db[LOGS][log_id] = dict(entry, created_at=entry.get("created_at") or _now_iso())
            self._write(db)

    def list_logs(self, user_id):
        with self._lock:
            return [dict(v, id=k) for k, v in self._read()[LOGS].items() if v["user_id"] == user_id]

    def delete_logs_for_item(self, item_id):
        with self._lock:
            db = self._read()
            db[LOGS] = {k: v for k, v in db[LOGS].items() if v["item_id"] != item_id}
            self._write(db)

    # ---- notifications (dismissed alert keys)
    def dismissed_keys(self, user_id):
        with self._lock:
            return {v["key"] for v in self._read()[NOTIFS].values() if v["user_id"] == user_id}

    def dismiss(self, user_id, item_id, key):
        with self._lock:
            db = self._read()
            db[NOTIFS][uuid.uuid5(uuid.NAMESPACE_URL, f"{user_id}:{key}").hex[:20]] = {
                "user_id": user_id, "item_id": item_id, "key": key, "dismissed_at": _now_iso()}
            self._write(db)

    # ---- sample data
    def delete_samples(self, user_id):
        with self._lock:
            db = self._read()
            ids = {k for k, v in db[FOOD].items() if v["user_id"] == user_id and v.get("is_sample")}
            db[FOOD] = {k: v for k, v in db[FOOD].items() if k not in ids}
            db[LOGS] = {k: v for k, v in db[LOGS].items()
                        if not (v["user_id"] == user_id and (v.get("is_sample") or v["item_id"] in ids))}
            db[NOTIFS] = {k: v for k, v in db[NOTIFS].items() if v["item_id"] not in ids}
            self._write(db)
            return len(ids)


class FirestoreStore:
    name = "firestore"

    def __init__(self):
        from firebase_admin import firestore
        init_firebase()
        self._fs = firestore
        self.db = firestore.client()

    @staticmethod
    def _clean(doc):
        d = doc.to_dict() or {}
        for k in ("created_at", "updated_at", "dismissed_at"):
            if k in d and hasattr(d[k], "isoformat"):
                d[k] = d[k].isoformat()
        d["id"] = doc.id
        return d

    def _where(self, coll, user_id):
        from google.cloud.firestore_v1.base_query import FieldFilter
        return self.db.collection(coll).where(filter=FieldFilter("user_id", "==", user_id))

    def list_items(self, user_id):
        return [self._clean(d) for d in self._where(FOOD, user_id).stream()]

    def get_item(self, item_id):
        doc = self.db.collection(FOOD).document(item_id).get()
        return self._clean(doc) if doc.exists else None

    def create_item(self, data):
        ts = self._fs.SERVER_TIMESTAMP
        ref = self.db.collection(FOOD).document()
        ref.set(dict(data, created_at=ts, updated_at=ts))
        return self._clean(ref.get())

    def update_item(self, item_id, fields):
        ref = self.db.collection(FOOD).document(item_id)
        if not ref.get().exists:
            return None
        ref.update(dict(fields, updated_at=self._fs.SERVER_TIMESTAMP))
        return self._clean(ref.get())

    def _delete_where_item(self, coll, item_id):
        for d in self.db.collection(coll).where("item_id", "==", item_id).stream():
            d.reference.delete()

    def delete_item(self, item_id):
        ref = self.db.collection(FOOD).document(item_id)
        if not ref.get().exists:
            return False
        ref.delete()
        self._delete_where_item(LOGS, item_id)
        self._delete_where_item(NOTIFS, item_id)
        return True

    def add_log(self, entry):
        data = dict(entry)
        created = data.pop("created_at", None)
        data["created_at"] = datetime.fromisoformat(created) if created else self._fs.SERVER_TIMESTAMP
        self.db.collection(LOGS).add(data)

    def list_logs(self, user_id):
        return [self._clean(d) for d in self._where(LOGS, user_id).stream()]

    def delete_logs_for_item(self, item_id):
        self._delete_where_item(LOGS, item_id)

    def dismissed_keys(self, user_id):
        return {d.to_dict()["key"] for d in self._where(NOTIFS, user_id).stream()}

    def dismiss(self, user_id, item_id, key):
        doc_id = uuid.uuid5(uuid.NAMESPACE_URL, f"{user_id}:{key}").hex
        self.db.collection(NOTIFS).document(doc_id).set({
            "user_id": user_id, "item_id": item_id, "key": key,
            "dismissed_at": self._fs.SERVER_TIMESTAMP})

    def delete_samples(self, user_id):
        ids = []
        for d in self._where(FOOD, user_id).stream():
            if (d.to_dict() or {}).get("is_sample"):
                ids.append(d.id)
                d.reference.delete()
        for d in self._where(LOGS, user_id).stream():
            v = d.to_dict() or {}
            if v.get("is_sample") or v.get("item_id") in ids:
                d.reference.delete()
        for i in ids:
            self._delete_where_item(NOTIFS, i)
        return len(ids)


_firebase_ready = False


def firebase_configured():
    return bool(os.getenv("FIREBASE_CREDENTIALS_JSON") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))


def init_firebase():
    """Initialise firebase-admin once. Credentials come from the server environment only."""
    global _firebase_ready
    if _firebase_ready:
        return
    import firebase_admin
    from firebase_admin import credentials
    if not firebase_admin._apps:
        raw = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if raw:
            cred = credentials.Certificate(json.loads(raw))
        else:
            cred = credentials.Certificate(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
        firebase_admin.initialize_app(cred)
    _firebase_ready = True


def get_store():
    mode = os.getenv("STORE_BACKEND", "auto").lower()
    if mode == "local":
        return LocalJsonStore()
    if mode == "firestore" or (mode == "auto" and firebase_configured()):
        return FirestoreStore()          # raises if misconfigured - no silent fallback
    return LocalJsonStore()
