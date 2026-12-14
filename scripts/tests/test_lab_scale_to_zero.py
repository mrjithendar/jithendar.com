"""The lab tool cache's scale to zero (moks-cms D-237, KAN-105) stays consistent. Reads the files only.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)
"""
from __future__ import annotations

import unittest
from pathlib import Path

import yaml

KUBERNETES = Path(__file__).resolve().parents[2] / "kubernetes"
UNSET = "SET-ME"
DOCS = [d for d in yaml.safe_load_all((KUBERNETES / "seo-agent-45-lab-tool-cache.yaml").read_text()) if d]
DEPLOYMENT = next(d for d in DOCS if d["kind"] == "Deployment")
SCALED = next(d for d in DOCS if d["kind"] == "ScaledObject")
AGENT = [d for d in yaml.safe_load_all((KUBERNETES / "seo-agent-40-seo-agent.yaml").read_text()) if d]
CONFIG = next(d for d in AGENT if d["kind"] == "ConfigMap" and d["metadata"]["name"] == "seo-agent-config")["data"]


class ScaleToZero(unittest.TestCase):
    def test_keda_owns_the_count_and_never_runs_two_pods_on_one_volume(self):
        self.assertNotIn("replicas", DEPLOYMENT["spec"])
        self.assertEqual("Recreate", DEPLOYMENT["spec"]["strategy"]["type"])
        spec = SCALED["spec"]
        self.assertEqual(("lab-tool-cache", 0, 1), (spec["scaleTargetRef"]["name"], spec["minReplicaCount"], spec["maxReplicaCount"]))

    def test_keda_reads_the_agents_demand(self):
        t = SCALED["spec"]["triggers"][0]
        self.assertEqual("metrics-api", t["type"])
        self.assertEqual("http://seo-agent.jithendar.svc.cluster.local:8080/internal/lab/demand", t["metadata"]["url"])
        self.assertEqual("tool_cache", t["metadata"]["valueLocation"])
        policies = [d for d in AGENT if d["kind"] == "NetworkPolicy" and d["metadata"]["name"] == "seo-agent"]
        froms = [f for rule in policies[0]["spec"]["ingress"] for f in rule.get("from", [])]
        self.assertTrue(any(f.get("namespaceSelector", {}).get("matchLabels", {}).get("kubernetes.io/metadata.name") == "keda" for f in froms))

    def test_the_idle_time_and_the_wake_time_are_set_together(self):
        idle = SCALED["spec"]["cooldownPeriod"]
        wake = CONFIG.get("SEO_LAB_TOOL_CACHE_WAKE_SECONDS")
        if idle == UNSET:
            self.assertIsNone(wake, "the wake time does nothing until the cache can scale to zero")
            self.skipTest("cooldownPeriod is SET-ME: the owner has not chosen the idle time; the cache stays at one pod")
        self.assertGreater(int(idle), 0)
        self.assertIsNotNone(wake, "set SEO_LAB_TOOL_CACHE_WAKE_SECONDS too: otherwise a run does not wait for a cold cache")
        self.assertGreater(int(wake), 0)


POOL = [d for d in yaml.safe_load_all((KUBERNETES / "seo-agent-55-lab-pool.yaml").read_text()) if d]


class BrowserImageOnEveryNode(unittest.TestCase):
    """moks-cms D-274: a DaemonSet keeps the browser image on every node, so a browser waking from zero skips the pull."""

    def test_the_keeper_runs_the_browsers_exact_image(self):
        browser = next(d for d in POOL if d["kind"] == "Deployment" and d["metadata"]["name"] == "lab-pool-browser")
        keeper = next(d for d in POOL if d["kind"] == "DaemonSet" and d["metadata"]["name"] == "lab-pool-browser-image")
        image = browser["spec"]["template"]["spec"]["containers"][0]["image"]
        self.assertIn("@sha256:", image)
        self.assertEqual([image], [c["image"] for c in keeper["spec"]["template"]["spec"]["containers"]])

    def test_the_keeper_is_outside_the_mesh_and_the_network(self):
        keeper = next(d for d in POOL if d["kind"] == "DaemonSet" and d["metadata"]["name"] == "lab-pool-browser-image")
        pod = keeper["spec"]["template"]
        self.assertEqual("false", pod["metadata"]["labels"]["sidecar.istio.io/inject"])
        self.assertFalse(pod["spec"]["automountServiceAccountToken"])
        policy = next(d for d in POOL if d["kind"] == "NetworkPolicy" and d["metadata"]["name"] == "lab-pool-browser-image")
        self.assertEqual({"app": "lab-pool-browser-image"}, policy["spec"]["podSelector"]["matchLabels"])
        self.assertEqual(["Ingress", "Egress"], policy["spec"]["policyTypes"])
        self.assertNotIn("ingress", policy["spec"])
        self.assertNotIn("egress", policy["spec"])


if __name__ == "__main__":
    unittest.main()
