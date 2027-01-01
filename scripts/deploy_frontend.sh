#!/usr/bin/env bash
# Usage: scripts/deploy_frontend.sh [stack-name]
# Fills frontend/config.js from the stack outputs, syncs the frontend to S3, clears the CloudFront cache.
set -euo pipefail
STACK="${1:-pronab-video}"
cd "$(dirname "$0")/.."
out() { aws cloudformation describe-stacks --stack-name "$STACK" --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
API=$(out ApiUrl); CLIENT=$(out UserPoolClientId); REGION=$(out Region)
BUCKET=$(out FrontendBucketName); DIST=$(out DistributionId)
cat > frontend/config.js <<EOF
window.APP_CONFIG = { API_BASE: "$API", CLIENT_ID: "$CLIENT", REGION: "$REGION" };
EOF
aws s3 sync frontend/ "s3://$BUCKET/" --delete
aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" >/dev/null
echo "Done. Open: $(out FrontendUrl)"
