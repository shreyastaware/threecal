#!/usr/bin/env bash
# Load app settings from a KEY=VALUE env file into SSM Parameter Store (SecureString) under /threecal/<env>/.
# The instance reads them on every deploy. Empty values are skipped (the app default applies).
# DATABASE_URL is ignored: the instance builds it from the RDS secret.
#
# Usage: infra/aws/scripts/put-params.sh <production|staging> <env-file>
# Keep the env file out of git (files ending in "env" are gitignored), one KEY=VALUE per line, no quotes.
set -euo pipefail

ENVIRONMENT_NAME="${1:?environment name, e.g. production}"
ENV_FILE="${2:?path to env file}"

while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in ''|'#'*) continue ;; esac
  key="${line%%=*}"
  value="${line#*=}"
  if [ "$key" = "$line" ] || ! [[ "$key" =~ ^[A-Z][A-Z0-9_]*$ ]]; then
    echo "skip: not a KEY=VALUE line" >&2
    continue
  fi
  if [ "$key" = DATABASE_URL ]; then
    echo "skip DATABASE_URL (built from the RDS secret)"
    continue
  fi
  if [ -z "$value" ]; then
    continue
  fi
  aws ssm put-parameter --name "/threecal/$ENVIRONMENT_NAME/$key" --type SecureString \
    --value "$value" --overwrite >/dev/null
  echo "set $key"
done < "$ENV_FILE"
