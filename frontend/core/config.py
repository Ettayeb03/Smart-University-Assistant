from __future__ import annotations

import os
from pathlib import Path

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 30
CHAT_TIMEOUT = 120
MAX_DOCUMENT_SIZE_BYTES = 100 * 1024 * 1024
MAX_DOCUMENT_SIZE_MB = MAX_DOCUMENT_SIZE_BYTES / (1024 * 1024)

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"
LOGO_PATH = FRONTEND_DIR / "assets" / "emsi_logo.png"
AUTH_COOKIE_COMPONENT_DIR = FRONTEND_DIR / "components" / "auth_cookie"
AUTH_COOKIE_NAME = "emsi_access_token"
