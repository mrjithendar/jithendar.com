"""scripts/rollouts-by-image.py: which workloads a manual deploy restarts for `restart` website / crews.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

Reads the rendered manifests of this repository and a few made-up ones; no cluster.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rollouts-by-image.py"
spec = importlib.util.spec_from_file_location("rollouts_by_image", SCRIPT)
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)

WEB = "ghcr.io/mrjithendar/moks-cms"
CREWS = "ghcr.io/mrjithendar/moks-cms-runner"


def deployment(name: str, image: str, init: str | None = None) -> dict:
    pod: dict = {"containers": [{"name": "c", "image": image}]}
    if init:
        pod["initContainers"] = [{"name": "i", "image": init}]
    return {"kind": "Deployment", "metadata": {"name": name}, "spec": {"template": {"spec": pod}}}


class Repository(unittest.TestCase):
    def test_tag_digest_and_registry_port(self):
        self.assertEqual(WEB, rb.repository(f"{WEB}:latest"))
        self.assertEqual(CREWS, rb.repository(f"{CREWS}:sha-abc@sha256:00ff"))
        self.assertEqual("registry:5000/team/app", rb.repository("registry:5000/team/app"))
        self.assertEqual("registry:5000/team/app", rb.repository("registry:5000/team/app:v1"))


class Workloads(unittest.TestCase):
    def test_exact_repository_never_a_prefix_and_init_containers_do_not_count(self):
        docs = [
            deployment("web", f"{WEB}:latest", init="ghcr.io/mrjithendar/practice-catalog:latest"),
            deployment("agent", f"{CREWS}:latest"),
            deployment("catalog-only", "nginx:1", init=f"{WEB}:latest"),
            {"kind": "Service", "metadata": {"name": "web"}},
        ]
        self.assertEqual(["deployment/web"], rb.workloads(docs, WEB))
        self.assertEqual(["deployment/agent"], rb.workloads(docs, CREWS))

    def test_this_repositorys_manifests(self):
        out = {}
        for group in ("site", "seo-agent"):
            rendered = subprocess.run(["bash", str(ROOT / "scripts" / "manifests.sh"), group], capture_output=True, text=True, check=True, cwd=ROOT).stdout
            out[group] = [d for d in yaml.safe_load_all(rendered) if d]
        docs = out["site"] + out["seo-agent"]
        self.assertEqual(["deployment/jithendar-com", "deployment/jithendar-com-worker"], rb.workloads(docs, WEB))
        self.assertEqual(["deployment/seo-agent"], rb.workloads(docs, CREWS))

    def test_command_line(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
            yaml.safe_dump_all([deployment("a", f"{CREWS}:latest"), deployment("b", f"{WEB}:latest")], f)
        r = subprocess.run([sys.executable, str(SCRIPT), CREWS, f.name], capture_output=True, text=True, check=False)
        self.assertEqual((0, "deployment/a\n"), (r.returncode, r.stdout))
        self.assertEqual(2, subprocess.run([sys.executable, str(SCRIPT), CREWS], capture_output=True, check=False).returncode)


if __name__ == "__main__":
    unittest.main()
