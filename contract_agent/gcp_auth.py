"""
Credential helper for environments without `gcloud auth application-default
login` on disk — e.g. Vercel serverless functions, which can't rely on a
locally-cached ADC file.

If GOOGLE_APPLICATION_CREDENTIALS_JSON is set (the raw service-account key
JSON *contents*, not a file path — Vercel env vars are strings, not files),
this builds explicit credentials from it. Otherwise returns None, so callers
fall back to Application Default Credentials — the path used in local dev
after `gcloud auth application-default login`, and inside Agent Engine itself.
"""

import json
import os
from functools import lru_cache


@lru_cache(maxsize=1)
def get_credentials():
    raw = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON")
    if not raw:
        return None
    from google.oauth2 import service_account

    info = json.loads(raw)
    # Explicit service-account credentials need an explicit scope — ADC gets
    # one assigned automatically, but `from_service_account_info` doesn't,
    # and an unscoped credential fails Vertex AI calls with "invalid_scope".
    return service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
