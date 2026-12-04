"""scripts/rollout-restart.py: every Deployment, StatefulSet and DaemonSet the cluster lists in the namespace is restarted,
the web app first.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'

A made-up kubectl; no cluster.
"""
from __future__ import annotations

import importlib.util
import json
import os
import selectors
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rollout-restart.py"
spec = importlib.util.spec_from_file_location("rollout_restart", SCRIPT)
rr = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = rr  # dataclasses look the module up
spec.loader.exec_module(rr)

WEB = "ghcr.io/mrjithendar/moks-cms:latest"
CREWS = "ghcr.io/mrjithendar/moks-cms-runner:latest"
PRACTICE = "ghcr.io/mrjithendar/practice-executor:4c62cba87a27"


def workload(kind: str, name: str, image: str, init: str | None = None, **spec) -> dict:
    pod: dict = {"containers": [{"name": name, "image": image}]}
    if init:
        pod["initContainers"] = [{"name": "init", "image": init}]
    return {"kind": kind, "metadata": {"name": name},
            "spec": {"selector": {"matchLabels": {"app": name}}, "template": {"spec": pod}, **spec}}


# What namespace jithendar ran on 2026-12-04, plus a StatefulSet and a DaemonSet.
JITHENDAR = [
    workload("Deployment", "seo-agent", CREWS),
    workload("Deployment", "practice-executor-api", PRACTICE),
    workload("Deployment", "jithendar-com", WEB, init="ghcr.io/mrjithendar/practice-catalog:latest"),
    workload("Deployment", "jithendar-com-worker", WEB, init="ghcr.io/mrjithendar/practice-catalog:latest"),
    workload("StatefulSet", "cache", "valkey/valkey:8"),
    workload("DaemonSet", "log-agent", "fluent/fluent-bit:4"),
]


class FakeKubectl:
    def __init__(self, items: list[dict], list_rc: int = 0, fail_restart: set[str] = frozenset(), not_ready: set[str] = frozenset()):
        self.items, self.list_rc, self.fail_restart, self.not_ready = items, list_rc, fail_restart, not_ready
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess:
        self.calls.append(args)
        verb = args[2:4] if args[2] == "rollout" else args[2:3]
        if verb == ["get"] and args[3] == rr.RESOURCES:
            if self.list_rc:
                return subprocess.CompletedProcess(args, self.list_rc, "", "Error from server (Forbidden): daemonsets.apps is forbidden")
            return subprocess.CompletedProcess(args, 0, json.dumps({"kind": "List", "items": self.items}), "")
        if verb == ["get"]:
            return subprocess.CompletedProcess(args, 0, "NAME  READY\npod-1  0/1\n", "")
        ref = args[4]
        if verb == ["rollout", "restart"]:
            rc = 1 if ref in self.fail_restart else 0
            return subprocess.CompletedProcess(args, rc, "" if rc else f"{ref} restarted", "forbidden" if rc else "")
        if verb == ["rollout", "status"]:
            rc = 1 if ref in self.not_ready else 0
            return subprocess.CompletedProcess(args, rc, "" if rc else f"{ref} successfully rolled out", "timed out" if rc else "")
        raise AssertionError(f"unexpected kubectl {args}")

    def did(self, verb: str) -> list[str]:
        return [c[4] for c in self.calls if c[2:4] == ["rollout", verb]]


def run(fake: FakeKubectl, first=("ghcr.io/mrjithendar/moks-cms",)):
    said: list[str] = []
    result = rr.restart_all("jithendar", list(first), "5m", run=fake, say=said.append)
    return result, said


class RestartAll(unittest.TestCase):
    def test_everything_the_cluster_lists_is_restarted_and_waited_for(self):
        fake = FakeKubectl(JITHENDAR)
        result, _ = run(fake)
        everything = sorted(f"{rr.KINDS[w['kind']]}/{w['metadata']['name']}" for w in JITHENDAR)
        self.assertTrue(result.ok)
        self.assertEqual(everything, sorted(fake.did("restart")))
        self.assertEqual(everything, sorted(fake.did("status")))
        self.assertEqual(everything, sorted(result.ready))
        self.assertEqual(["-n", "jithendar", "get", rr.RESOURCES, "-o", "json"], fake.calls[0])

    def test_the_web_app_is_ready_before_the_rest_restart(self):
        fake = FakeKubectl(JITHENDAR)
        run(fake)
        steps = [(c[3], c[4]) for c in fake.calls if c[2] == "rollout"]
        web = {"deployment/jithendar-com", "deployment/jithendar-com-worker"}
        first_other = next(i for i, (_, ref) in enumerate(steps) if ref not in web)
        self.assertEqual(web, {ref for _, ref in steps[:first_other]})
        self.assertEqual({"restart", "status"}, {verb for verb, _ in steps[:first_other]})
        self.assertNotIn("deployment/jithendar-com", {ref for _, ref in steps[first_other:]})

    def test_the_order_goes_by_container_image_not_init_containers_or_tags(self):
        found = rr.workloads(JITHENDAR + [workload("Deployment", "pinned-web", "ghcr.io/mrjithendar/moks-cms@sha256:" + "a" * 64)])
        early, late = rr.waves(found, ["ghcr.io/mrjithendar/moks-cms:latest"])
        self.assertEqual(["deployment/jithendar-com", "deployment/jithendar-com-worker", "deployment/pinned-web"], [w.ref for w in early])
        self.assertIn("deployment/seo-agent", [w.ref for w in late])  # moks-cms-runner is another repository

    def test_without_first_everything_is_one_wave(self):
        self.assertEqual(1, len(rr.waves(rr.workloads(JITHENDAR), [])))

    def test_a_not_ready_workload_fails_the_run_but_the_rest_still_restart(self):
        fake = FakeKubectl(JITHENDAR, not_ready={"deployment/jithendar-com"})
        result, said = run(fake)
        self.assertFalse(result.ok)
        self.assertEqual(["deployment/jithendar-com"], result.failed)
        self.assertIn("deployment/seo-agent", fake.did("restart"))
        self.assertTrue(any(s.startswith("::error::deployment/jithendar-com was not ready within 5m") for s in said), said)
        self.assertIn(["-n", "jithendar", "get", "pods", "-l", "app=jithendar-com", "-o", "wide"], fake.calls)

    def test_a_refused_restart_fails_the_run_and_is_not_waited_for(self):
        fake = FakeKubectl(JITHENDAR, fail_restart={"daemonset/log-agent"})
        result, _ = run(fake)
        self.assertFalse(result.ok)
        self.assertEqual(["daemonset/log-agent"], result.failed)
        self.assertNotIn("daemonset/log-agent", fake.did("status"))

    def test_an_unreadable_list_fails_and_restarts_nothing(self):
        fake = FakeKubectl(JITHENDAR, list_rc=1)
        result, said = run(fake)
        self.assertFalse(result.ok)
        self.assertEqual([], fake.did("restart"))
        self.assertIn("forbidden", result.markdown())
        self.assertTrue(said[0].startswith("::error::"))

    def test_an_empty_namespace_is_not_an_error(self):
        result, said = run(FakeKubectl([]))
        self.assertTrue(result.ok)
        self.assertIn("nothing restarted", result.markdown())
        self.assertTrue(said[0].startswith("::notice::"))

    def test_paused_and_on_delete_workloads_are_left_with_a_warning(self):
        items = [
            workload("Deployment", "paused", WEB, paused=True),
            workload("StatefulSet", "db", "postgres:18", updateStrategy={"type": "OnDelete"}),
            workload("DaemonSet", "agent", "x/y:1", updateStrategy={"type": "RollingUpdate"}),
        ]
        fake = FakeKubectl(items)
        result, said = run(fake)
        self.assertTrue(result.ok)
        self.assertEqual(["daemonset/agent"], fake.did("restart"))
        self.assertEqual(2, sum(s.startswith("::warning::") for s in said))
        self.assertEqual(2, len(result.skipped))

    def test_image_repository(self):
        for image, repo in [
            ("ghcr.io/mrjithendar/moks-cms:latest", "ghcr.io/mrjithendar/moks-cms"),
            ("ghcr.io/mrjithendar/moks-cms@sha256:abc", "ghcr.io/mrjithendar/moks-cms"),
            ("ghcr.io/mrjithendar/moks-cms:pr-1@sha256:abc", "ghcr.io/mrjithendar/moks-cms"),
            ("registry:5000/x/y", "registry:5000/x/y"),
            ("registry:5000/x/y:1", "registry:5000/x/y"),
            ("nginx", "nginx"),
        ]:
            self.assertEqual(repo, rr.repository(image), image)

    def test_each_line_is_flushed_as_it_happens(self):
        """In CI stdout is a pipe: block-buffered output showed every restart at the step's end time."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "kubectl"
            # Lists one Deployment, then hangs on `rollout status` until killed: whatever was printed before that
            # must already be on stdout.
            stub.write_text(
                "#!/bin/sh\n"
                "case \"$3 $4\" in\n"
                "  'get deployments.apps,statefulsets.apps,daemonsets.apps') echo '{\"items\": [{\"kind\": \"Deployment\", \"metadata\": {\"name\": \"web\"}, \"spec\": {}}]}' ;;\n"
                "  'rollout restart') echo 'deployment.apps/web restarted' ;;\n"
                "  'rollout status') sleep 30 ;;\n"
                "esac\n")
            stub.chmod(0o755)
            proc = subprocess.Popen(["python3", str(SCRIPT), "--namespace", "jithendar"], stdout=subprocess.PIPE,
                                    env={"KUBECTL": str(stub), "PATH": "/usr/bin:/bin"})
            out = b""
            try:  # well before the stub's sleep ends: buffered output would only come then
                deadline = time.monotonic() + 10
                with selectors.DefaultSelector() as sel:
                    sel.register(proc.stdout, selectors.EVENT_READ)
                    while out.count(b"\n") < 2 and time.monotonic() < deadline:
                        if sel.select(timeout=max(0.0, deadline - time.monotonic())):
                            chunk = os.read(proc.stdout.fileno(), 4096)
                            if not chunk:
                                break
                            out += chunk
            finally:
                proc.kill()
                proc.wait()
                proc.stdout.close()
            self.assertEqual(["Wave 1 of 1: deployment/web", "deployment.apps/web restarted"], out.decode().splitlines()[:2])

    def test_summary_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "kubectl"
            stub.write_text("#!/bin/sh\necho '{\"items\": []}'\n")
            stub.chmod(0o755)
            summary = Path(tmp) / "summary.md"
            env = {"KUBECTL": str(stub), "PATH": "/usr/bin:/bin"}
            r = subprocess.run(["python3", str(SCRIPT), "--namespace", "jithendar", "--summary", str(summary)],
                               capture_output=True, text=True, env=env, check=False)
            self.assertEqual(0, r.returncode, r.stderr)
            self.assertIn("### Restarted in namespace jithendar", summary.read_text())


class RolesCanRestart(unittest.TestCase):
    """The deploy (github-ci-applier) and moks-cms's release (github-ci-restarter) list and restart every kind."""

    @staticmethod
    def verbs(path: str, role: str, resource: str) -> set[str]:
        docs = [d for d in yaml.safe_load_all((ROOT / "kubernetes" / path).read_text()) if d]
        rules = next(d for d in docs if d["kind"] == "Role" and d["metadata"]["name"] == role)["rules"]
        return {v for r in rules if "apps" in r["apiGroups"] and resource in r["resources"] for v in r["verbs"]}

    def test_both_roles(self):
        for path, role in [("85-ci-applier.yaml", "github-ci-applier"), ("86-ci-restarter.yaml", "github-ci-restarter")]:
            for resource in ("deployments", "statefulsets", "daemonsets"):
                with self.subTest(role=role, resource=resource):
                    self.assertLessEqual({"get", "list", "watch", "patch"}, self.verbs(path, role, resource))

    def test_the_restarter_can_do_nothing_else(self):
        docs = [d for d in yaml.safe_load_all((ROOT / "kubernetes" / "86-ci-restarter.yaml").read_text()) if d]
        rules = next(d for d in docs if d["kind"] == "Role")["rules"]
        for rule in rules:
            writes = set(rule["verbs"]) - {"get", "list", "watch"}
            with self.subTest(rule=rule):
                if writes:
                    self.assertEqual({"patch"}, writes)
                    self.assertEqual(["apps"], rule["apiGroups"])
                    self.assertEqual({"deployments", "statefulsets", "daemonsets"}, set(rule["resources"]))
                self.assertNotIn("secrets", rule["resources"])
        self.assertFalse([d for d in docs if d["kind"] in ("ClusterRole", "ClusterRoleBinding")])


if __name__ == "__main__":
    unittest.main()
