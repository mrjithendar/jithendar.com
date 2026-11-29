"""scripts/preflight-deploy.py: what it reads from rendered manifests, and when it refuses."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

SCRIPT = Path(__file__).resolve().parents[1] / "preflight-deploy.py"
spec = importlib.util.spec_from_file_location("preflight", SCRIPT)
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)

JOB = "spec: {template: {spec: {serviceAccountName: flow-runner, containers: [{name: flow, image: 'ghcr.io/o/runner:sha-{build}'}]}}}"
DOCS = [
    {"kind": "Deployment", "metadata": {"name": "a"}, "spec": {"template": {"spec": {"serviceAccountName": "manager", "initContainers": [{"image": "ghcr.io/o/catalog:latest"}], "containers": [{"image": "ghcr.io/o/web:latest"}, {"image": "docker.io/library/redis:8"}]}}}},
    {"kind": "ConfigMap", "data": {"job.yaml": JOB, "PLAIN": "not: [valid"}},
]


def run(mode: str, **patches) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".yaml") as f, contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()):
        yaml.safe_dump_all(DOCS, f)
        f.flush()
        with mock.patch.multiple(preflight, **patches):
            code = preflight.main(["preflight", mode, f.name])
        return code, err.getvalue()


class Preflight(unittest.TestCase):
    def test_every_ghcr_image_is_checked_including_the_run_pod_template(self) -> None:
        seen: list[str] = []
        code, _ = run("images", pullable=lambda image: seen.append(image) or True)
        self.assertEqual(0, code)
        self.assertEqual(["ghcr.io/o/catalog:latest", "ghcr.io/o/runner:sha-{build}", "ghcr.io/o/web:latest"], seen)
        self.assertEqual(("o/runner", "latest"), preflight.reference("ghcr.io/o/runner:sha-{build}"))
        self.assertEqual(("o/web", "sha256:ab"), preflight.reference("ghcr.io/o/web@sha256:ab"))

    def test_an_image_that_cannot_be_pulled_stops_the_deploy(self) -> None:
        code, err = run("images", pullable=lambda image: "runner" not in image)
        self.assertEqual(1, code)
        self.assertIn("::error::ghcr.io/o/runner:latest cannot be pulled", err)

    def test_a_missing_account_of_this_namespace_stops_the_deploy(self) -> None:
        code, err = run("accounts", account_exists=lambda name: False)
        self.assertEqual(1, code)
        self.assertIn("ServiceAccount jithendar/manager does not exist", err)
        self.assertNotIn("flow-runner", err)  # the run pod's lives in another namespace


if __name__ == "__main__":
    unittest.main()
