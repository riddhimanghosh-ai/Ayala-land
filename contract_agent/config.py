"""Central configuration, loaded from environment (.env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root (one level up from this package).
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# --- Data locations ---
DATA_DIR = PROJECT_ROOT / "data"
CONTRACTS_PDF_DIR = DATA_DIR / "contracts"
EXTRACTED_DIR = DATA_DIR / "extracted"

# --- Gemini / Vertex ---
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")
GOOGLE_CLOUD_LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
USE_VERTEX = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "TRUE").upper() == "TRUE"

# --- Document AI (Phase 3) ---
DOCAI_LOCATION = os.getenv("DOCAI_LOCATION", "us")
DOCAI_PROCESSOR_ID = os.getenv("DOCAI_PROCESSOR_ID", "")

# --- Vertex AI Search (Phase 3) ---
VERTEX_SEARCH_LOCATION = os.getenv("VERTEX_SEARCH_LOCATION", "global")
VERTEX_SEARCH_DATASTORE_ID = os.getenv("VERTEX_SEARCH_DATASTORE_ID", "")
VERTEX_SEARCH_ENGINE_ID = os.getenv("VERTEX_SEARCH_ENGINE_ID", "")

# --- GCS ---
GCS_BUCKET = os.getenv("GCS_BUCKET", "")

# --- Deployed Agent Engine resource (apps/web calls this remotely for chat;
# it never runs the ADK Router in-process, so it never needs google-adk) ---
AGENT_ENGINE_RESOURCE_NAME = os.getenv("AGENT_ENGINE_RESOURCE_NAME", "")

# The demo's "current date" — pinned so renewal math is reproducible.
# Matches DEMO_TODAY in data/generate_contracts.py.
DEMO_TODAY = os.getenv("DEMO_TODAY", "2026-07-22")

# --- Gmail sending (Review Queue "Approve & send") ---
# SMTP + a Gmail "App Password" (myaccount.google.com/apppasswords, requires
# 2-Step Verification). Gmail enforces that the SMTP "From" matches this
# authenticated address (or one of its verified "Send mail as" aliases) — it
# will rewrite or reject an arbitrary spoofed From, regardless of what a user
# types in the UI. Leave unset to keep sending disabled.
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
