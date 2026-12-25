import os
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
(ROOT / "tests/bin/aws").chmod(0o755)  # GitHub's web upload drops the executable bit


def run(script, tmp_path, **env):
    calls, output = tmp_path / "calls", tmp_path / "output"
    calls.touch()
    output.touch()
    full_env = {
        **os.environ,
        "PATH": f"{ROOT / 'tests/bin'}{os.pathsep}{os.environ['PATH']}",
        "AWS_CALLS": str(calls),
        "GITHUB_OUTPUT": str(output),
        **env,
    }
    result = subprocess.run(
        ["bash", str(ROOT / "scripts" / script)], env=full_env, capture_output=True, text=True
    )
    outputs = dict(line.split("=", 1) for line in output.read_text().splitlines())
    return result, calls.read_text().splitlines(), outputs


def publish(tmp_path, **env):
    defaults = {
        "PYTHON_VERSION": "3.14",
        "LAYER_NAME": "my-layer",
        "BUCKET_NAME": "my-bucket",
        "BUCKET_PATH": "layers/",
        "AWS_SHARE_ACCOUNT_ID": "",
        "LAYER_ZIP": "/tmp/lambda_layer.zip",
    }
    return run("publish.sh", tmp_path, **{**defaults, **env})


@pytest.mark.parametrize("version", ["3.10", "3.13", "3.14"])
def test_valid_python_versions(tmp_path, version):
    result, _, _ = run("validate.sh", tmp_path, PYTHON_VERSION=version, AWS_SHARE_ACCOUNT_ID="")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("version", ["3.1", "3.7", "3", "", "3.14; echo hi"])
def test_invalid_python_versions(tmp_path, version):
    result, _, _ = run("validate.sh", tmp_path, PYTHON_VERSION=version, AWS_SHARE_ACCOUNT_ID="")
    assert result.returncode == 1
    assert "::error::" in result.stdout


@pytest.mark.parametrize("account, code", [("", 0), ("*", 0), ("111122223333", 0), ("1234", 1), ("all", 1)])
def test_account_id_check(tmp_path, account, code):
    result, _, _ = run("validate.sh", tmp_path, PYTHON_VERSION="3.14", AWS_SHARE_ACCOUNT_ID=account)
    assert result.returncode == code


def test_layer_is_private_by_default(tmp_path):
    result, calls, _ = publish(tmp_path)
    assert result.returncode == 0, result.stderr
    assert not any("add-layer-version-permission" in call for call in calls)


def test_publish_uploads_and_sets_outputs(tmp_path):
    _, calls, outputs = publish(tmp_path)
    assert calls[0] == "s3 cp /tmp/lambda_layer.zip s3://my-bucket/layers/my-layer-314.zip"
    assert "--compatible-runtimes python3.14" in calls[1]
    assert "S3Bucket=my-bucket,S3Key=layers/my-layer-314.zip" in calls[1]
    arn = "arn:aws:lambda:us-east-1:111122223333:layer:my-layer-314"
    assert outputs == {
        "layer_name": "my-layer-314",
        "layer_version": "7",
        "layer_arn": arn,
        "layer_version_arn": f"{arn}:7",
    }


def test_shares_with_one_account(tmp_path):
    result, calls, _ = publish(tmp_path, AWS_SHARE_ACCOUNT_ID="444455556666")
    assert "--version-number 7 --principal 444455556666" in calls[-1]
    assert "::warning::" not in result.stdout


def test_public_layer_needs_a_star_and_warns(tmp_path):
    result, calls, _ = publish(tmp_path, AWS_SHARE_ACCOUNT_ID="*")
    assert "--principal *" in calls[-1]
    assert "::warning::" in result.stdout


def test_failed_publish_stops_the_step(tmp_path):
    result, _, outputs = publish(tmp_path, AWS_FAIL_ON="publish-layer-version", AWS_SHARE_ACCOUNT_ID="*")
    assert result.returncode != 0
    assert outputs == {}


def test_build_puts_packages_under_python(tmp_path):
    archive = tmp_path / "layer.zip"
    result, _, _ = run(
        "build.sh",
        tmp_path,
        LAYER_DIRECTORY=str(ROOT / "tests/fixtures/requirements_folder"),
        LAYER_ZIP=str(archive),
    )
    assert result.returncode == 0, result.stderr
    assert "python/six.py" in zipfile.ZipFile(archive).namelist()


def test_build_without_requirements_fails(tmp_path):
    result, _, _ = run("build.sh", tmp_path, LAYER_DIRECTORY=str(tmp_path), LAYER_ZIP=str(tmp_path / "x.zip"))
    assert result.returncode == 1
    assert "No requirements.txt" in result.stdout
