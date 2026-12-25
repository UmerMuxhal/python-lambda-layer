#!/usr/bin/env bash
# Install requirements.txt into python/ and zip it, outside the checked-out repository.
set -euo pipefail

requirements="$LAYER_DIRECTORY/requirements.txt"
if [[ ! -f "$requirements" ]]; then
  echo "::error::No requirements.txt found in \"$LAYER_DIRECTORY\"."
  exit 1
fi

build_dir="$(mktemp -d)"
trap 'rm -rf "$build_dir"' EXIT
mkdir "$build_dir/python"

# Run pip inside layer_directory, so relative paths in requirements.txt resolve there.
(cd "$LAYER_DIRECTORY" && python -m pip install --disable-pip-version-check -r requirements.txt -t "$build_dir/python")

rm -f "$LAYER_ZIP"
(cd "$build_dir" && zip -qr "$LAYER_ZIP" python)
