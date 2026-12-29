#!/usr/bin/env bash
# Build the API image for arm64, push it to ECR and roll it out on the instance with SSM Run Command.
#
# Usage: infra/aws/scripts/deploy.sh [stack-name]        (default: threecal-production)
# Uses the usual AWS environment (AWS_PROFILE, AWS_REGION). Optional:
#   IMAGE_TAG     tag to build and deploy (default: current git commit)
#   BUILDX_FLAGS  extra `docker buildx build` flags (CI passes GitHub Actions cache settings)
set -euo pipefail

STACK_NAME="${1:-threecal-production}"
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

output() {
  aws cloudformation describe-stacks --stack-name "$STACK_NAME" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

REPOSITORY="$(output EcrRepositoryUri)"
INSTANCE_ID="$(output InstanceId)"
TAG="${IMAGE_TAG:-$(git -C "$ROOT" rev-parse --short=12 HEAD)}"
if [ -z "${IMAGE_TAG:-}" ] && [ -n "$(git -C "$ROOT" status --porcelain -- backend)" ]; then
  # Uncommitted backend changes: don't reuse the commit's tag for a different image.
  TAG="$TAG-dirty-$(date +%s)"
fi

echo "==> Building $REPOSITORY:$TAG (linux/arm64)"
aws ecr get-login-password | docker login --username AWS --password-stdin "${REPOSITORY%%/*}"
# shellcheck disable=SC2086
docker buildx build --platform linux/arm64 ${BUILDX_FLAGS:-} \
  --tag "$REPOSITORY:$TAG" --tag "$REPOSITORY:latest" --push "$ROOT/backend"

echo "==> Deploying $TAG to $INSTANCE_ID"
COMMAND_ID="$(aws ssm send-command \
  --instance-ids "$INSTANCE_ID" \
  --document-name AWS-RunShellScript \
  --comment "threecal deploy $TAG" \
  --parameters "commands=[\"/usr/local/bin/threecal-deploy $TAG\"],executionTimeout=[\"900\"]" \
  --query Command.CommandId --output text)"

STATUS=Pending
for _ in $(seq 1 180); do
  STATUS="$(aws ssm get-command-invocation --command-id "$COMMAND_ID" --instance-id "$INSTANCE_ID" \
    --query Status --output text 2>/dev/null || echo Pending)"
  case "$STATUS" in Success|Failed|Cancelled|TimedOut) break ;; esac
  sleep 5
done

aws ssm get-command-invocation --command-id "$COMMAND_ID" --instance-id "$INSTANCE_ID" \
  --query "[StandardOutputContent, StandardErrorContent]" --output text | tail -40
echo "==> Deploy status: $STATUS"
[ "$STATUS" = Success ]
