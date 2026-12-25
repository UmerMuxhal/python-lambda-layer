# Publish an AWS Lambda layer for Python

[![CI](https://github.com/UmerMuxhal/python-lambda-layer/actions/workflows/ci.yml/badge.svg)](https://github.com/UmerMuxhal/python-lambda-layer/actions/workflows/ci.yml)
[![GitHub Marketplace](https://img.shields.io/badge/GitHub-Marketplace-blue.svg)](https://github.com/marketplace/actions/python-lambda-layer)

This action installs the packages in your `requirements.txt`, zips them as a Lambda layer, uploads the zip to S3 and publishes a new layer version. The layer is private to your AWS account unless you choose to share it.

## Usage

```yaml
name: publish-python-lambda-layer
on:
  push:
    branches: [main]

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: ${{ secrets.AWS_REGION }}

      - name: Publish the layer
        id: layer
        uses: UmerMuxhal/python-lambda-layer@v2
        with:
          python_version: "3.14"
          layer_name: my-lambda-layer
          layer_directory: requirements_folder
          bucket_name: my-s3-bucket
          bucket_path: layers/

      - name: Use the new layer version
        run: echo "${{ steps.layer.outputs.layer_version_arn }}"
```

The action checks out your repository itself, so files created by earlier steps may be removed.

## Inputs

| Name | Required | Default | Description |
|---|---|---|---|
| `layer_name` | Yes | | Name of the layer. The Python version is added to the end. |
| `bucket_name` | Yes | | S3 bucket the zip is uploaded to. |
| `python_version` | No | `"3.14"` | A [Python version that Lambda supports](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html), 3.10 or later. Put it in quotes. |
| `layer_directory` | No | `./` | Directory that contains `requirements.txt`. |
| `bucket_path` | No | | Key prefix in the bucket. End it with a slash, for example `layers/`. |
| `aws_account_id` | No | | Account to share the layer with. Empty keeps it private. `"*"` lets every AWS account use and download it. |

## Outputs

| Name | Example |
|---|---|
| `layer_name` | `my-lambda-layer-314` |
| `layer_version` | `7` |
| `layer_arn` | `arn:aws:lambda:us-east-1:111122223333:layer:my-lambda-layer-314` |
| `layer_version_arn` | `arn:aws:lambda:us-east-1:111122223333:layer:my-lambda-layer-314:7` |

Use `layer_version_arn` to attach the layer to a function.

## AWS permissions

- `s3:PutObject` and `s3:GetObject` on the bucket path
- `lambda:PublishLayerVersion`
- `lambda:AddLayerVersionPermission`, only if you set `aws_account_id`

## Compiled packages

Packages are installed for the runner's processor. Build on an x86_64 runner for x86_64 functions, and on an arm64 runner for arm64 functions.

## Upgrading from v1

- **Layers are now private by default.** v1 shared every layer version with all AWS accounts unless you set `aws_account_id`. To keep sharing publicly, set `aws_account_id: "*"`.
- **Versions published with v1 stay public.** Upgrading doesn't change them. To make one private, run:

  ```bash
  aws lambda get-layer-version-policy --layer-name my-lambda-layer-38 --version-number 1
  aws lambda remove-layer-version-permission --layer-name my-lambda-layer-38 --version-number 1 --statement-id STATEMENT_ID_FROM_THE_POLICY
  ```

- **The default Python version is now 3.14**, up from 3.7. Versions below 3.10 are rejected.
- **Outputs now work.** v1 never exposed them to later steps.

## License

MIT
