#!/usr/bin/env bash
# Fail on bad inputs before anything is built or uploaded.
set -euo pipefail

if [[ ! "$PYTHON_VERSION" =~ ^3\.[0-9]+$ ]]; then
  echo "::error::python_version must look like \"3.14\", got \"$PYTHON_VERSION\"."
  exit 1
fi

if (( ${PYTHON_VERSION#3.} < 10 )); then
  echo "::error::python_version \"$PYTHON_VERSION\" is not supported. If you meant 3.10, put it in quotes: YAML reads 3.10 as 3.1."
  exit 1
fi

if [[ -n "$AWS_SHARE_ACCOUNT_ID" && "$AWS_SHARE_ACCOUNT_ID" != "*" && ! "$AWS_SHARE_ACCOUNT_ID" =~ ^[0-9]{12}$ ]]; then
  echo "::error::aws_account_id must be empty, a 12-digit account ID, or \"*\"."
  exit 1
fi
