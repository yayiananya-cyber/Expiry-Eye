"""Authentication.

AUTH_REQUIRED=true  -> every /api request needs a Firebase ID token
                       (Authorization: Bearer <token>); we verify it with firebase-admin
                       and use the token's uid as user_id. Ownership is then enforced
                       on every record access.
AUTH_REQUIRED=false -> single shared 'demo_user' (development / demo only).
"""
import os

from flask import request

DEMO_USER = "demo_user"


class AuthError(Exception):
    def __init__(self, message, status=401):
        super().__init__(message)
        self.message, self.status = message, status


def auth_required():
    return os.getenv("AUTH_REQUIRED", "false").lower() == "true"


def current_user_id():
    if not auth_required():
        return DEMO_USER
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthError("Sign in to continue.")
    try:
        from firebase_admin import auth as fb_auth
        from database import init_firebase
        init_firebase()
        decoded = fb_auth.verify_id_token(header[7:])
        return decoded["uid"]
    except AuthError:
        raise
    except Exception:
        raise AuthError("Your session is invalid or expired. Sign in again.")
