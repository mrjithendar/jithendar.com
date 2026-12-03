"""scripts/kube-api-egress.py points the kube-api-egress NetworkPolicies at the API server's live address.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

2026-11-30: the seo-agent policy allowed the API at 10.0.0.0/8 (Hetzner's private control plane); on Contabo the API
server is the master's public IP, so the agent could not start a single flow run. Reads files and a stub kubectl only.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "kube-api-egress.py"

spec = importlib.util.spec_from_file_location("kube_api_egress", SCRIPT)
egress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(egress)

SLICE = {"addressType": "IPv4", "endpoints": [{"addresses": ["203.0.113.7"], "conditions": {"ready": True}}], "ports": [{"name": "https", "port": 6443, "protocol": "TCP"}]}


def docs(name: str) -> list[dict]:
    return [d for d in yaml.safe_load_all((ROOT / "kubernetes" / name).read_text()) if d]


def run(*args: str, path: str | None = None) -> subprocess.CompletedProcess:
    env = {**os.environ, "GITHUB_STEP_SUMMARY": ""}
    if path is not None:
        env["PATH"] = path
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, check=False)


class Manifests(unittest.TestCase):
    def test_the_agent_reaches_the_api_only_through_the_labelled_policy(self) -> None:
        policies = {d["metadata"]["name"]: d for d in docs("seo-agent-40-seo-agent.yaml") if d["kind"] == "NetworkPolicy"}
        api = policies["seo-agent-kube-api"]
        self.assertTrue(egress.is_api_policy(api))
        self.assertEqual({"app": "seo-agent"}, api["spec"]["podSelector"]["matchLabels"])
        self.assertEqual([{"to": [{"ipBlock": {"cidr": "77.216.153.132/32"}}], "ports": [{"port": 6443, "protocol": "TCP"}]}], api["spec"]["egress"])
        # The main policy no longer opens 6443 anywhere: the labelled one is the only way to the API.
        main = policies["seo-agent"]["spec"]["egress"]
        self.assertEqual([], [r for r in main if any(p.get("port") == 6443 for p in r.get("ports") or [])])
        self.assertFalse(egress.is_api_policy(policies["seo-agent"]))

    def test_ci_may_read_that_one_endpointslice(self) -> None:
        rbac = docs("85-ci-applier.yaml")
        role = next(d for d in rbac if d["kind"] == "ClusterRole" and d["metadata"]["name"] == "github-ci-applier-kube-api")
        self.assertEqual([{"apiGroups": ["discovery.k8s.io"], "resources": ["endpointslices"], "resourceNames": ["kubernetes"], "verbs": ["get"]}], role["rules"])
        binding = next(d for d in rbac if d["kind"] == "ClusterRoleBinding" and d["metadata"]["name"] == "github-ci-applier-kube-api")
        self.assertEqual([{"kind": "ServiceAccount", "name": "github-ci-applier", "namespace": "jithendar"}], binding["subjects"])


class Rewrite(unittest.TestCase):
    def rendered(self) -> Path:
        d = Path(tempfile.mkdtemp())
        f = d / "seo-agent.yaml"
        f.write_text(yaml.safe_dump_all(docs("seo-agent-40-seo-agent.yaml"), sort_keys=False))
        return f

    def test_the_live_address_replaces_the_committed_one_and_nothing_else_changes(self) -> None:
        f = self.rendered()
        before = list(yaml.safe_load_all(f.read_text()))
        slice_file = f.with_name("slice.json")
        slice_file.write_text(json.dumps(SLICE))
        r = run("--endpointslice", str(slice_file), str(f))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("Git has 77.216.153.132/32", r.stdout)  # a moved control plane is reported
        after = list(yaml.safe_load_all(f.read_text()))
        for b, a in zip(before, after, strict=True):
            if b and b["metadata"]["name"] in ("seo-agent-kube-api", "seo-lab-k3s-ro-kube-api"):
                self.assertEqual([{"to": [{"ipBlock": {"cidr": "203.0.113.7/32"}}], "ports": [{"port": 6443, "protocol": "TCP"}]}], a["spec"]["egress"])
            else:
                self.assertEqual(b, a)

    def test_the_same_address_is_reported_without_a_warning(self) -> None:
        live = {**SLICE, "endpoints": [{"addresses": ["77.216.153.132"], "conditions": {"ready": True}}]}
        lines = egress.rewrite(docs("seo-agent-40-seo-agent.yaml"), *egress.api_server(live))
        self.assertEqual(
            [
                "NetworkPolicy jithendar/seo-agent-kube-api: the API server at 77.216.153.132/32 port 6443",
                "NetworkPolicy jithendar/seo-lab-k3s-ro-kube-api: the API server at 77.216.153.132/32 port 6443",
            ],
            lines,
        )

    def test_several_control_planes_and_ipv6(self) -> None:
        live = {
            "endpoints": [
                {"addresses": ["10.0.0.2"], "conditions": {"ready": True}},
                {"addresses": ["10.0.0.3"], "conditions": {"ready": False}},  # not serving: left out
                {"addresses": ["2001:db8::1"]},
            ],
            "ports": [{"name": "https", "port": 6443, "protocol": "TCP"}],
        }
        self.assertEqual((["10.0.0.2/32", "2001:db8::1/128"], [6443]), egress.api_server(live))

    def test_a_slice_without_a_ready_address_stops_the_deploy(self) -> None:
        with self.assertRaises(RuntimeError):
            egress.api_server({"endpoints": [{"addresses": ["10.0.0.3"], "conditions": {"ready": False}}], "ports": [{"port": 6443}]})

    def stub_kubectl(self, body: str) -> str:
        d = Path(tempfile.mkdtemp())
        k = d / "kubectl"
        k.write_text("#!/bin/sh\n" + body)
        k.chmod(0o755)
        return f"{d}:{os.environ['PATH']}"

    def test_forbidden_keeps_the_committed_address_with_a_warning(self) -> None:
        f = self.rendered()
        before = f.read_text()
        r = run(str(f), path=self.stub_kubectl('echo \'Error from server (Forbidden): endpointslices.discovery.k8s.io "kubernetes" is forbidden\' >&2\nexit 1\n'))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("::warning::", r.stdout)
        self.assertIn("Contabo k3s CI access", r.stdout)
        self.assertEqual(before, f.read_text())

    def test_any_other_kubectl_failure_stops_the_deploy(self) -> None:
        f = self.rendered()
        r = run(str(f), path=self.stub_kubectl("echo 'Unable to connect to the server' >&2\nexit 1\n"))
        self.assertEqual(1, r.returncode)
        self.assertIn("::error::", r.stdout)

    def test_kubectl_is_asked_for_exactly_that_slice(self) -> None:
        f = self.rendered()
        log = f.with_name("args")
        r = run(str(f), path=self.stub_kubectl(f'echo "$@" > {log}\ncat <<EOF\n{json.dumps(SLICE)}\nEOF\n'))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual("get endpointslices.discovery.k8s.io kubernetes --namespace default -o json", log.read_text().strip())
        self.assertIn("203.0.113.7/32", f.read_text())


if __name__ == "__main__":
    unittest.main()
