"""The lab's throwaway vCluster per run (moks-cms D-302, D-325, KAN-130): the template the SEO agent makes each cluster
from, the slot namespaces moks-lab-1..N (one per run slot) with the agent's rights there, their quotas and network
rules, and how the agent reaches them."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
KUBERNETES = ROOT / "kubernetes"
LAB = "flow-runs-20-moks-lab.yaml"
AGENT = "seo-agent-40-seo-agent.yaml"
TEMPLATE_FILE = "seo-agent-42-lab-vcluster.yaml"
# The large run size's code defaults in moks-cms (seo-agent/app/execution/lab.py LARGE_CPU / LARGE_MEMORY, D-288):
# the owner's 2 CPU / 2 GiB. The ConfigMap may set SEO_LAB_LARGE_CPU / SEO_LAB_LARGE_MEMORY instead.
LARGE = {"cpu": "2", "memory": "2Gi"}
GHCR = re.compile(r"^ghcr\.io/mrjithendar/lab-emulators:[a-z0-9.-]+@sha256:[0-9a-f]{64}$")


def documents(name: str) -> list[dict]:
    return [d for d in yaml.safe_load_all((KUBERNETES / name).read_text(encoding="utf-8")) if d]


def one(name: str, kind: str, resource: str, namespace: str | None = None) -> dict:
    return next(
        d for d in documents(name) if d["kind"] == kind and d["metadata"]["name"] == resource and namespace in (None, d["metadata"].get("namespace"))
    )


CONFIG = one(AGENT, "ConfigMap", "seo-agent-config")["data"]
SANDBOX = yaml.safe_load(one(AGENT, "ConfigMap", "seo-agent-lab-jobs")["data"]["sandbox-job.yaml"])["spec"]["template"]["spec"]["containers"][0]
TEMPLATE = {d["kind"]: d for d in yaml.safe_load_all(one(TEMPLATE_FILE, "ConfigMap", "seo-agent-lab-vcluster")["data"]["vcluster.yaml"]) if d}
VCLUSTER_CONFIG = yaml.safe_load(TEMPLATE["Secret"]["stringData"]["config.yaml"])
POD = TEMPLATE["Deployment"]["spec"]["template"]["spec"]
# One slot namespace per run slot (D-325: vCluster allows one cluster per namespace).
SLOTS = CONFIG["SEO_LAB_VCLUSTER_NAMESPACES"].split(",")


def quantity(q: str) -> float:
    units = {"m": 1e-3, "Ki": 2**10, "Mi": 2**20, "Gi": 2**30}
    for suffix, factor in units.items():
        if str(q).endswith(suffix):
            return float(str(q)[: -len(suffix)]) * factor
    return float(q)


class Template(unittest.TestCase):
    def test_it_is_a_service_its_config_and_a_deployment_named_for_the_agent_to_rename(self) -> None:
        self.assertEqual({"Secret", "Service", "Deployment"}, set(TEMPLATE))
        self.assertEqual("lab-vc-run", TEMPLATE["Service"]["metadata"]["name"])
        self.assertEqual("vc-config-lab-vc-run", TEMPLATE["Secret"]["metadata"]["name"])
        self.assertEqual({"vcluster-config"}, {v["name"] for v in POD["volumes"] if "secret" in v})
        self.assertNotIn("volumeClaimTemplates", TEMPLATE["Deployment"]["spec"])  # throwaway: emptyDir only

    def test_it_is_vcluster_0_38_with_the_k8s_distro(self) -> None:
        self.assertEqual("vcluster-0.38.0", TEMPLATE["Service"]["metadata"]["labels"]["chart"])
        self.assertTrue(VCLUSTER_CONFIG["controlPlane"]["distro"]["k8s"]["enabled"])

    def test_every_image_is_a_pinned_ghcr_copy(self) -> None:
        images = [c["image"] for c in [*POD["initContainers"], *POD["containers"]]]
        images.append(VCLUSTER_CONFIG["controlPlane"]["coredns"]["deployment"]["image"])
        rewrite = VCLUSTER_CONFIG["sync"]["toHost"]["pods"]["rewriteHosts"]["initContainer"]["image"]
        images.append(f"{rewrite['registry']}/{rewrite['repository']}:{rewrite['tag']}")
        self.assertEqual(4, len(images))
        for image in images:
            self.assertRegex(image, GHCR)

    def test_the_agent_makes_no_rbac_and_the_cluster_uses_the_shared_accounts(self) -> None:
        self.assertEqual("lab-vcluster", POD["serviceAccountName"])
        advanced = VCLUSTER_CONFIG["controlPlane"]["advanced"]
        self.assertEqual(("lab-vcluster", False), (advanced["serviceAccount"]["name"], advanced["serviceAccount"]["enabled"]))
        self.assertEqual(("lab-vcluster-workload", False), (advanced["workloadServiceAccount"]["name"], advanced["workloadServiceAccount"]["enabled"]))
        self.assertFalse(VCLUSTER_CONFIG["rbac"]["role"]["enabled"])
        self.assertFalse(VCLUSTER_CONFIG["rbac"]["clusterRole"]["enabled"])

    def test_the_control_plane_gets_the_default_run_size_as_its_limits(self) -> None:
        syncer = next(c for c in POD["containers"] if c["name"] == "syncer")
        for k in ("cpu", "memory"):
            self.assertEqual(quantity(SANDBOX["resources"]["limits"][k]), quantity(syncer["resources"]["limits"][k]), k)

    def test_the_kubeconfig_names_the_service_as_the_certificate_does(self) -> None:
        # Rendered for the first slot; the agent replaces lab-vc-run.<that namespace> with <name>.<slot>.
        self.assertEqual(f"https://lab-vc-run.{SLOTS[0]}:443", VCLUSTER_CONFIG["exportKubeConfig"]["server"])
        self.assertEqual({SLOTS[0]}, {d["metadata"]["namespace"] for d in TEMPLATE.values()})

    def test_the_rendered_values_are_the_committed_ones(self) -> None:
        values = yaml.safe_load((ROOT / "scripts" / "lab-vcluster" / "values.yaml").read_text(encoding="utf-8"))
        image = values["controlPlane"]["statefulSet"]["image"]
        self.assertIn(f"{image['registry']}/{image['repository']}:{image['tag']}", [c["image"] for c in POD["containers"]])
        self.assertEqual(values["controlPlane"]["coredns"]["deployment"]["image"], VCLUSTER_CONFIG["controlPlane"]["coredns"]["deployment"]["image"])


class Namespace(unittest.TestCase):
    def test_there_is_one_slot_namespace_per_run_slot(self) -> None:
        self.assertEqual([f"moks-lab-{n}" for n in range(1, int(CONFIG["SEO_LAB_EMULATOR_MAX_RUNS"]) + 1)], SLOTS)
        self.assertNotIn("SEO_LAB_VCLUSTER_NAMESPACE", CONFIG)
        self.assertEqual(SLOTS, [d["metadata"]["name"] for d in documents(LAB) if d["kind"] == "Namespace"])
        # Every slot has the same objects as the first.
        first = sorted((d["kind"], d["metadata"]["name"]) for d in documents(LAB) if d["metadata"].get("namespace") == SLOTS[0])
        for ns in SLOTS:
            self.assertEqual(first, sorted((d["kind"], d["metadata"]["name"]) for d in documents(LAB) if d["metadata"].get("namespace") == ns), ns)
            strip = lambda d: {k: v for k, v in d.items() if k != "metadata"}  # noqa: E731
            for kind, name in first:
                self.assertEqual(
                    yaml.safe_dump(strip(one(LAB, kind, name, SLOTS[0]))).replace(SLOTS[0], "SLOT"),
                    yaml.safe_dump(strip(one(LAB, kind, name, ns))).replace(ns, "SLOT"),
                    f"{ns} {kind} {name}",
                )

    def test_the_agent_points_at_the_mounted_template_and_the_namespace(self) -> None:
        agent = one(AGENT, "Deployment", "seo-agent")["spec"]["template"]["spec"]
        mount = next(m for m in agent["containers"][0]["volumeMounts"] if m["name"] == "lab-vcluster")
        volume = next(v for v in agent["volumes"] if v["name"] == "lab-vcluster")
        self.assertEqual("seo-agent-lab-vcluster", volume["configMap"]["name"])
        self.assertEqual(f"{mount['mountPath']}/vcluster.yaml", CONFIG["SEO_LAB_VCLUSTER_TEMPLATE"])

    def test_the_agent_may_only_make_read_and_delete_a_runs_cluster_there(self) -> None:
        role = one(LAB, "Role", "seo-agent-vcluster", SLOTS[0])
        granted = {(g, r): set(rule["verbs"]) for rule in role["rules"] for g in rule["apiGroups"] for r in rule["resources"]}
        self.assertEqual(
            {
                ("", "services"): {"create", "get", "list", "delete"},
                ("", "secrets"): {"create", "get", "list", "delete"},
                ("apps", "deployments"): {"create", "get", "list", "delete"},
                ("", "pods"): {"get", "list"},
            },
            granted,
        )
        binding = one(LAB, "RoleBinding", "seo-agent-vcluster", SLOTS[0])
        self.assertEqual([{"kind": "ServiceAccount", "name": "seo-agent-manager", "namespace": "jithendar"}], binding["subjects"])

    def test_nothing_in_a_slot_reaches_another_namespace_or_the_cluster(self) -> None:
        for d in documents(LAB):
            if d["kind"] in ("Role", "RoleBinding", "ServiceAccount", "ResourceQuota", "LimitRange", "NetworkPolicy"):
                self.assertIn(d["metadata"]["namespace"], SLOTS, d["metadata"]["name"])
            if d["kind"] == "RoleBinding" and d["metadata"]["name"] == "lab-vcluster":
                self.assertEqual([d["metadata"]["namespace"]], [s["namespace"] for s in d["subjects"]])
            self.assertNotIn(d["kind"], ("ClusterRole", "ClusterRoleBinding"))

    def test_each_slots_quota_is_one_large_run(self) -> None:
        large = {"cpu": CONFIG.get("SEO_LAB_LARGE_CPU", LARGE["cpu"]), "memory": CONFIG.get("SEO_LAB_LARGE_MEMORY", LARGE["memory"])}
        for ns in SLOTS:
            hard = one(LAB, "ResourceQuota", "lab-vclusters", ns)["spec"]["hard"]
            self.assertEqual({"limits.cpu", "limits.memory"}, set(hard))
            self.assertEqual(quantity(large["cpu"]), quantity(hard["limits.cpu"]))
            self.assertEqual(quantity(large["memory"]), quantity(hard["limits.memory"]))

    def test_containers_default_to_the_default_size_and_never_exceed_the_large_size(self) -> None:
        limit = one(LAB, "LimitRange", "lab-vclusters")["spec"]["limits"][0]
        self.assertEqual("Container", limit["type"])
        for k in ("cpu", "memory"):
            self.assertEqual(quantity(SANDBOX["resources"]["limits"][k]), quantity(limit["default"][k]))
            self.assertEqual(quantity(SANDBOX["resources"]["requests"][k]), quantity(limit["defaultRequest"][k]))
            self.assertEqual(quantity(LARGE[k]), quantity(limit["max"][k]))

    def test_the_namespace_is_outside_the_mesh(self) -> None:
        for ns in SLOTS:
            self.assertEqual("disabled", one(LAB, "Namespace", ns)["metadata"]["labels"]["istio-injection"])


class Network(unittest.TestCase):
    def test_only_lab_sandbox_pods_reach_a_control_plane_from_outside(self) -> None:
        api = one(LAB, "NetworkPolicy", "lab-vcluster-api")["spec"]
        self.assertEqual({"app": "vcluster"}, api["podSelector"]["matchLabels"])
        self.assertEqual(
            [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "jithendar"}}, "podSelector": {"matchLabels": {"app": "seo-lab-sandbox"}}}],
            api["ingress"][0]["from"],
        )
        sandbox = one(AGENT, "NetworkPolicy", "seo-lab-sandbox")["spec"]["egress"]
        rule = next(r for r in sandbox if any("matchExpressions" in t.get("namespaceSelector", {}) for t in r["to"]))
        self.assertEqual([{"key": "kubernetes.io/metadata.name", "operator": "In", "values": SLOTS}], rule["to"][0]["namespaceSelector"]["matchExpressions"])
        self.assertEqual({"app": "vcluster"}, rule["to"][0]["podSelector"]["matchLabels"])
        self.assertEqual([{"port": 8443, "protocol": "TCP"}], rule["ports"])

    def test_the_namespace_has_no_internet(self) -> None:
        policy = one(LAB, "NetworkPolicy", "lab-vclusters")["spec"]
        self.assertEqual({}, policy["podSelector"])
        self.assertEqual(["Ingress", "Egress"], policy["policyTypes"])
        for rule in policy["egress"]:
            self.assertFalse([t for t in rule["to"] if "ipBlock" in t])
        kube_api = one(LAB, "NetworkPolicy", "lab-vcluster-kube-api")["spec"]["egress"]
        self.assertEqual([{"port": 6443, "protocol": "TCP"}], kube_api[0]["ports"])
        self.assertTrue(kube_api[0]["to"][0]["ipBlock"]["cidr"].endswith("/32"))


if __name__ == "__main__":
    unittest.main()
