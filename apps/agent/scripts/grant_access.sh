#!/usr/bin/env bash
# ============================================================================
#  HAND THIS TO THE yash-test PROJECT OWNER (Yash).
#
#  Grants riddhiman.ghosh@devxlabs.ai the least-privilege roles needed to build
#  the Ayala Land Contract & Legal Agent on Gemini Enterprise, and enables the
#  one missing API (Document AI). Safe to re-run (idempotent).
#
#  Run:  bash grant_access.sh
# ============================================================================
set -euo pipefail

PROJECT="yash-test-495112"
MEMBER="user:riddhiman.ghosh@devxlabs.ai"

echo ">> Enabling Document AI (Vertex AI + Vertex AI Search are already on)..."
gcloud services enable documentai.googleapis.com --project="$PROJECT"

echo ">> Granting roles to ${MEMBER}..."
ROLES=(
  roles/aiplatform.user                    # run Gemini models + deploy to Agent Engine
  roles/discoveryengine.admin              # create/manage the Vertex AI Search data store
  roles/documentai.editor                  # create/use the Document AI contract processor
  roles/storage.admin                      # create the GCS staging bucket + upload contracts
  roles/serviceusage.serviceUsageConsumer  # use the enabled APIs with this project's quota
  roles/iam.serviceAccountUser             # act-as the runtime SA when deploying Agent Engine
)
for ROLE in "${ROLES[@]}"; do
  echo "   - ${ROLE}"
  gcloud projects add-iam-policy-binding "$PROJECT" \
    --member="$MEMBER" --role="$ROLE" --condition=None --quiet >/dev/null
done

echo ""
echo ">> Done. riddhiman.ghosh can now build on ${PROJECT}."
