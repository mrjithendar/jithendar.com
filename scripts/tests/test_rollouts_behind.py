"""scripts/rollouts-behind.py: which workloads a deploy restarts because their pods run an older image than the registry.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

Made-up registry answers and pods; no cluster, no network.
"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rollouts-behind.py"
spec = importlib.util.spec_from_file_location("rollouts_behind", SCRIPT)
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)

WEB = "ghcr.io/mrjithendar/moks-cms:latest"
CREWS = "ghcr.io/mrjithendar/moks-cms-runner:latest"
OLD, NEW = "sha256:" + "a" * 64, "sha256:" + "b" * 64


def deployment(name: str, image: str, policy: str | None = "Always", labels: dict | None = None, kind: str = "Deployment") -> dict:
    c: dict = {"name": name, "image": image}
    if policy:
        c["imagePullPolicy"] = policy
    return {"kind": kind, "metadata": {"name": name},
            "spec": {"selector": {"matchLabels": labels if labels is not None else {"app": name}}, "template": {"spec": {"containers": [c]}}}}


def pod(name: str, container: str, digest: str, image: str = "ghcr.io/x/y", deleting: bool = False) -> dict:
    meta: dict = {"name": name}
    if deleting:
        meta["deletionTimestamp"] = "2026-12-04T08:00:00Z"
    return {"metadata": meta, "status": {"containerStatuses": [{"name": container, "imageID": f"{image}@{digest}"}]}}


class Behind(unittest.TestCase):
    def run_behind(self, docs, registry: dict, pods_by_app: dict):
        warnings: list[str] = []
        asked: list[str] = []

        def lookup(image):
            asked.append(image)
            return registry.get(image)

        out = rb.behind(docs, "jithendar", lookup=lookup, pods=lambda ns, labels: pods_by_app.get(labels.get("app")), warn=warnings.append)
        return out, warnings, asked

    def test_the_2026_12_04_case_agent_behind_site_current(self):
        docs = [deployment("jithendar-com", WEB), deployment("seo-agent", CREWS)]
        out, warnings, asked = self.run_behind(
            docs,
            {WEB: NEW, CREWS: NEW},
            {"jithendar-com": [pod("web-1", "jithendar-com", NEW)], "seo-agent": [pod("agent-1", "seo-agent", OLD)]},
        )
        self.assertEqual(["deployment/seo-agent"], out)
        self.assertTrue(any("seo-agent is behind the registry" in w and "agent-1" in w for w in warnings), warnings)

    def test_one_old_pod_of_several_is_enough_and_a_terminating_pod_does_not_count(self):
        docs = [deployment("web", WEB), deployment("worker", WEB)]
        out, _, asked = self.run_behind(
            docs,
            {WEB: NEW},
            {"web": [pod("web-1", "web", NEW), pod("web-2", "web", OLD)], "worker": [pod("w-1", "worker", NEW), pod("w-0", "worker", OLD, deleting=True)]},
        )
        self.assertEqual(["deployment/web"], out)
        self.assertEqual([WEB], asked, "the registry is asked once per image")

    def test_docker_runtime_image_ids_compare_by_digest(self):
        docs = [deployment("web", WEB)]
        same = {"metadata": {"name": "p"}, "status": {"containerStatuses": [{"name": "web", "imageID": f"docker-pullable://ghcr.io/mrjithendar/moks-cms@{NEW}"}]}}
        self.assertEqual([], self.run_behind(docs, {WEB: NEW}, {"web": [same]})[0])

    def test_only_containers_a_restart_moves(self):
        docs = [
            deployment("pinned", "ghcr.io/mrjithendar/moks-cms@" + NEW),          # by digest: always what it names
            deployment("sticky", "ghcr.io/mrjithendar/moks-cms:v1", policy=None),  # IfNotPresent by default for a tag
            deployment("cached", WEB, policy="IfNotPresent"),                      # a restart keeps the node's copy
            deployment("hub", "nginx:latest"),                                     # not ghcr.io
            deployment("default-latest", WEB, policy=None),                        # Always by default for :latest
        ]
        pods = {name: [pod(f"{name}-1", name, OLD)] for name in ("pinned", "sticky", "cached", "hub", "default-latest")}
        out, _, asked = self.run_behind(docs, {WEB: NEW, "ghcr.io/mrjithendar/moks-cms:v1": NEW}, pods)
        self.assertEqual(["deployment/default-latest"], out)
        self.assertEqual([WEB], asked)

    def test_statefulsets_count_other_kinds_do_not(self):
        docs = [deployment("db", WEB, kind="StatefulSet"), {"kind": "Service", "metadata": {"name": "web"}}, None]
        self.assertEqual(["statefulset/db"], self.run_behind(docs, {WEB: NEW}, {"db": [pod("db-0", "db", OLD)]})[0])

    def test_what_cannot_be_read_is_left_out_with_a_warning(self):
        docs = [
            deployment("no-registry", WEB),
            deployment("no-pods", CREWS),
            deployment("no-selector", WEB, labels={}),
        ]
        out, warnings, _ = self.run_behind(docs, {CREWS: NEW}, {"no-registry": [pod("a", "no-registry", OLD)], "no-pods": None})
        self.assertEqual([], out)
        joined = "\n".join(warnings)
        self.assertIn("deployment/no-registry: ghcr.io/mrjithendar/moks-cms:latest could not be read from the registry", joined)
        self.assertIn("deployment/no-pods: not checked against the registry (its pods could not be read)", joined)
        self.assertIn("deployment/no-selector: not checked against the registry (its selector is not plain matchLabels)", joined)

    def test_no_pods_yet_is_not_behind(self):
        self.assertEqual([], self.run_behind([deployment("web", WEB)], {WEB: NEW}, {"web": []})[0])


class Helpers(unittest.TestCase):
    def test_tag_of(self):
        self.assertEqual("latest", rb.tag_of("ghcr.io/a/b"))
        self.assertEqual("sha-1", rb.tag_of("ghcr.io/a/b:sha-1"))
        self.assertEqual("v1", rb.tag_of("registry:5000/a/b:v1"))
        self.assertEqual("latest", rb.tag_of("registry:5000/a/b"))
        self.assertIsNone(rb.tag_of("ghcr.io/a/b@" + NEW))

    def test_digest_of(self):
        self.assertEqual(NEW, rb.digest_of(f"ghcr.io/a/b@{NEW}"))
        self.assertEqual(NEW, rb.digest_of(f"docker-pullable://ghcr.io/a/b@{NEW}"))
        self.assertEqual(NEW, rb.digest_of(NEW))


class Manifests(unittest.TestCase):
    def test_lab_jobs_pull_always_and_flow_runs_keep_their_immutable_tag(self):
        import yaml

        text = (ROOT / "kubernetes" / "seo-agent-40-seo-agent.yaml").read_text(encoding="utf-8")
        docs = [d for d in yaml.safe_load_all(text) if d]
        labs = next(d for d in docs if d["kind"] == "ConfigMap" and d["metadata"]["name"] == "seo-agent-lab-jobs")
        for key, job in labs["data"].items():
            container = yaml.safe_load(job)["spec"]["template"]["spec"]["containers"][0]
            self.assertTrue(container["image"].endswith("moks-cms-lab:latest"), key)
            self.assertEqual("Always", container["imagePullPolicy"], key)
        flow = next(d for d in docs if d["kind"] == "ConfigMap" and d["metadata"]["name"] == "seo-agent-flow-job")
        container = yaml.safe_load(flow["data"]["job.yaml"])["spec"]["template"]["spec"]["containers"][0]
        self.assertIn("sha-{build}", container["image"])


if __name__ == "__main__":
    unittest.main()
