"""Firebase Admin SDK initialization.

Reads service-account credentials from environment variables (set in backend/.env).
Called once at import time; subsequent imports reuse the already-initialized app.
"""

import firebase_admin
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials

from src.config.settings import settings


def _build_service_account() -> dict:
    """Construct the service-account dict from individual env vars."""
    private_key = settings.FIREBASE_PRIVATE_KEY
    # pydantic reads \n as literal backslash-n from .env; normalise to real newlines
    if "\\n" in private_key and "\n" not in private_key:
        private_key = private_key.replace("\\n", "\n")
    return {
        "type": "service_account",
        "project_id": settings.FIREBASE_PROJECT_ID,
        "private_key_id": settings.FIREBASE_PRIVATE_KEY_ID,
        "private_key": private_key,
        "client_email": settings.FIREBASE_CLIENT_EMAIL,
        "client_id": settings.FIREBASE_CLIENT_ID,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": settings.FIREBASE_CLIENT_CERT_URL,
        "universe_domain": "googleapis.com",
    }


def _init_firebase() -> None:
    if firebase_admin._apps:
        return
    sa = _build_service_account()
    cred = credentials.Certificate(sa)
    firebase_admin.initialize_app(cred)


_init_firebase()

auth = firebase_auth

__all__ = ["auth"]
