#!/usr/bin/env bash
# Usage: scripts/create_user.sh email "Full Name" "Password123" [stack-name]
# Creates a user by hand (open sign up is switched off). The password is set as permanent.
set -euo pipefail
EMAIL="$1"; NAME="$2"; PASS="$3"; STACK="${4:-pronab-video}"
POOL=$(aws cloudformation describe-stacks --stack-name "$STACK" --query "Stacks[0].Outputs[?OutputKey=='UserPoolId'].OutputValue" --output text)
aws cognito-idp admin-create-user --user-pool-id "$POOL" --username "$EMAIL" --message-action SUPPRESS \
  --user-attributes Name=email,Value="$EMAIL" Name=email_verified,Value=true Name=name,Value="$NAME"
aws cognito-idp admin-set-user-password --user-pool-id "$POOL" --username "$EMAIL" --password "$PASS" --permanent
echo "User created: $EMAIL"
