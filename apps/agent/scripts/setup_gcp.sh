#!/usr/bin/env bash
# ============================================================================
#  Phase 3, step 1 — stage contracts in Cloud Storage.
#
#  Vertex AI Search and Document AI both ingest documents from a GCS bucket.
#  This creates the bucket, uploads the 14 contract PDFs, and generates the
#  metadata manifest (JSONL) that Vertex AI Search uses to index each PDF with
#  its contract id as the document id (so citations map to real contracts).
#
#  Run from the repo root, AFTER Yash grants access:  bash apps/agent/scripts/setup_gcp.sh
# ============================================================================
set -euo pipefail

PROJECT="${GOOGLE_CLOUD_PROJECT:-yash-test-495112}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
BUCKET="gs://${PROJECT}-ayala-contracts"

echo ">> Project: $PROJECT   Bucket: $BUCKET"

# Make sure the APIs we depend on are on (no-op if already enabled).
gcloud services enable aiplatform.googleapis.com discoveryengine.googleapis.com \
  documentai.googleapis.com storage.googleapis.com --project="$PROJECT"

# Create the bucket if it doesn't exist.
if ! gcloud storage buckets describe "$BUCKET" >/dev/null 2>&1; then
  gcloud storage buckets create "$BUCKET" --project="$PROJECT" --location="$REGION"
  echo ">> Created $BUCKET"
else
  echo ">> Bucket already exists"
fi

# Upload the contract PDFs.
echo ">> Uploading contract PDFs..."
gcloud storage cp "data/contracts/"*.pdf "$BUCKET/contracts/" --project="$PROJECT"

# Build the Vertex AI Search metadata manifest (one JSON object per line).
echo ">> Building search metadata manifest..."
python3 - "$BUCKET" <<'PY'
import json, sys, glob, os
bucket = sys.argv[1]
lines = []
for path in sorted(glob.glob("data/extracted/*.json")):
    if os.path.basename(path).startswith("_"):
        continue
    c = json.load(open(path))
    cid = c["id"]
    lines.append(json.dumps({
        "id": cid,
        "structData": {
            "title": c["title"],
            "type": c["type"],
            "ayala_entity": c["ayala_entity"],
            "counterparty": c["counterparty"],
            "project": c.get("project"),
        },
        "content": {
            "mimeType": "application/pdf",
            "uri": f"{bucket}/contracts/{cid}.pdf",
        },
    }))
open("data/search_manifest.jsonl", "w").write("\n".join(lines) + "\n")
print(f"   wrote data/search_manifest.jsonl ({len(lines)} docs)")
PY

gcloud storage cp data/search_manifest.jsonl "$BUCKET/" --project="$PROJECT"

echo ""
echo ">> Staging complete."
echo "   Add to your .env:  GCS_BUCKET=${BUCKET}"
