#!/usr/bin/env bash
# ============================================================================
#  HAND THIS TO THE yash-test PROJECT OWNER (Yash) — needed ONLY once the web
#  app (apps/web) is deployed somewhere off Google Cloud (e.g. Vercel), where
#  it can't use `gcloud auth application-default login`. It authenticates
#  instead as this service account via GOOGLE_APPLICATION_CREDENTIALS_JSON.
#
#  The service account ayala-web-console@yash-test-495112.iam.gserviceaccount.com
#  already exists (created by this session) but currently has NO roles —
#  riddhiman.ghosh@devxlabs.ai can create service accounts on this project but
#  cannot grant IAM roles (no setIamPolicy permission). This script grants the
#  minimum roles the deployed web app needs: read-only access to call the
#  already-deployed Agent Engine resource, run Document AI, and query Vertex
#  AI Search. It does NOT need write access to anything.
#
#  Run:  bash grant_service_account_access.sh
# ============================================================================
set -euo pipefail

PROJECT="yash-test-495112"
SA_EMAIL="ayala-web-console@${PROJECT}.iam.gserviceaccount.com"

echo ">> Granting roles to ${SA_EMAIL}..."
ROLES=(
  roles/aiplatform.user        # call the deployed Agent Engine resource (chat)
  roles/documentai.viewer      # run the existing Document AI processor (Ingestion tab)
  roles/discoveryengine.viewer # query the existing Vertex AI Search engine (Q&A grounding)
)
for ROLE in "${ROLES[@]}"; do
  echo "   - ${ROLE}"
  gcloud projects add-iam-policy-binding "$PROJECT" \
    --member="serviceAccount:${SA_EMAIL}" --role="$ROLE" --condition=None --quiet >/dev/null
done

echo ""
echo ">> Done. The web app can now authenticate as ${SA_EMAIL} once its"
echo "   private key JSON is set as GOOGLE_APPLICATION_CREDENTIALS_JSON."
