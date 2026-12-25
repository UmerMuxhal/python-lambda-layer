#!/usr/bin/env bash
# Upload the zip, publish a layer version, set outputs and share it only when asked.
set -euo pipefail

full_name="${LAYER_NAME}-${PYTHON_VERSION//./}"
key="${BUCKET_PATH}${full_name}.zip"

aws s3 cp "$LAYER_ZIP" "s3://${BUCKET_NAME}/${key}"

response="$(aws lambda publish-layer-version \
  --layer-name "$full_name" \
  --compatible-runtimes "python${PYTHON_VERSION}" \
  --description "${LAYER_NAME} layer" \
  --content "S3Bucket=${BUCKET_NAME},S3Key=${key}" \
  --output json)"

version="$(jq -er '.Version' <<<"$response")"
{
  echo "layer_name=$full_name"
  echo "layer_version=$version"
  echo "layer_arn=$(jq -er '.LayerArn' <<<"$response")"
  echo "layer_version_arn=$(jq -er '.LayerVersionArn' <<<"$response")"
} >> "$GITHUB_OUTPUT"

if [[ -z "$AWS_SHARE_ACCOUNT_ID" ]]; then
  echo "Layer is private to this AWS account."
  exit 0
fi

if [[ "$AWS_SHARE_ACCOUNT_ID" == "*" ]]; then
  echo "::warning::aws_account_id is \"*\", so every AWS account can use and download this layer version."
fi

# A new layer version has no permissions yet, so a fixed statement ID can't clash.
aws lambda add-layer-version-permission \
  --layer-name "$full_name" \
  --version-number "$version" \
  --principal "$AWS_SHARE_ACCOUNT_ID" \
  --statement-id "GrantAccountAccess" \
  --action lambda:GetLayerVersion
