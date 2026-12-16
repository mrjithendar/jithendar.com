"""Flow runs in their own pods (moks-cms D-114): the web and worker Deployments, the manager's rights, the run pod's
template and its network rules, all in namespace jithendar."""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
KUBERNETES = ROOT / "kubernetes"


def documents(name: str) -> list[dict]:
    return [d for d in yaml.safe_load_all((KUBERNETES / name).read_text(encoding="utf-8")) if d]


def one(name: str, kind: str, resource: str) -> dict:
    return next(d for d in documents(name) if d["kind"] == kind and d["metadata"]["name"] == resource)


def env(container: dict) -> dict:
    return {e["name"]: e for e in container["env"]}


SITE = "30-jithendar-com.yaml"
AGENT = "seo-agent-40-seo-agent.yaml"
ACCESS = "flow-runs-10-access.yaml"
WEB = one(SITE, "Deployment", "jithendar-com")["spec"]["template"]
WORKER = one(SITE, "Deployment", "jithendar-com-worker")["spec"]["template"]
MANAGER = one(AGENT, "Deployment", "seo-agent")["spec"]["template"]
CONFIG = one(AGENT, "ConfigMap", "seo-agent-config")["data"]
JOB = yaml.safe_load(one(AGENT, "ConfigMap", "seo-agent-flow-job")["data"]["job.yaml"])
POD = JOB["spec"]["template"]


# The worker's own settings beside WEB_ROLE: its graceful stop (moks-cms D-375).
WORKER_ONLY = ("NEXT_MANUAL_SIG_HANDLE", "WORKER_DRAIN_SECONDS")


class WebAndWorker(unittest.TestCase):
    def test_the_web_pod_runs_the_site_only(self) -> None:
        self.assertEqual(["web"], [c["name"] for c in WEB["spec"]["containers"]])
        self.assertEqual("web", env(WEB["spec"]["containers"][0])["WEB_ROLE"]["value"])

    def test_the_worker_is_the_web_container_with_another_role(self) -> None:
        web, worker = WEB["spec"]["containers"][0], WORKER["spec"]["containers"][0]
        self.assertEqual("worker", env(worker)["WEB_ROLE"]["value"])
        own = ("WEB_ROLE", *WORKER_ONLY)
        self.assertEqual({k: v for k, v in env(web).items() if k not in own}, {k: v for k, v in env(worker).items() if k not in own})
        for field in ("image", "envFrom", "volumeMounts", "resources", "securityContext"):
            self.assertEqual(web[field], worker[field], field)
        self.assertEqual(WEB["spec"]["volumes"], WORKER["spec"]["volumes"])
        self.assertEqual(WEB["spec"]["initContainers"], WORKER["spec"]["initContainers"])

    def test_a_release_waits_for_the_workers_backup(self) -> None:
        """moks-cms D-375: the worker stops gracefully, within its grace period; the web pods keep Next's quick stop."""
        worker, web = env(WORKER["spec"]["containers"][0]), env(WEB["spec"]["containers"][0])
        self.assertEqual("true", worker["NEXT_MANUAL_SIG_HANDLE"]["value"])
        self.assertGreater(WORKER["spec"]["terminationGracePeriodSeconds"], int(worker["WORKER_DRAIN_SECONDS"]["value"]))
        self.assertGreaterEqual(int(worker["WORKER_DRAIN_SECONDS"]["value"]), 20 * 60)  # a full backup takes about 15 minutes
        self.assertFalse(set(WORKER_ONLY) & set(web))

    def test_only_the_worker_takes_callbacks_and_only_web_pods_take_visitors(self) -> None:
        self.assertEqual({"app": "jithendar-com-worker"}, one(SITE, "Service", "jithendar-com-internal")["spec"]["selector"])
        self.assertEqual({"app": "jithendar-com"}, one(SITE, "Service", "jithendar-com")["spec"]["selector"])
        self.assertNotEqual(WEB["metadata"]["labels"]["app"], WORKER["metadata"]["labels"]["app"])
        self.assertEqual("http://jithendar-com-internal.jithendar:9465", CONFIG["SEO_AGENT_CALLBACK_URL"])

    def test_prometheus_still_finds_both(self) -> None:
        selector = one("70-observability.yaml", "Service", "jithendar-com-metrics")["spec"]["selector"]
        for template in (WEB, WORKER):
            self.assertTrue(selector.items() <= template["metadata"]["labels"].items())


class PracticeCatalog(unittest.TestCase):
    def test_the_ci_deployer_may_restart_every_deployment_that_loads_the_catalog(self) -> None:
        loads = {
            d["metadata"]["name"]
            for d in documents(SITE)
            if d["kind"] == "Deployment" and any("practice-catalog" in c["image"] for c in d["spec"]["template"]["spec"].get("initContainers", []))
        }
        role = one("80-ci-deployer.yaml", "Role", "github-ci-deployer")
        may = {n for rule in role["rules"] if "patch" in rule["verbs"] for n in rule.get("resourceNames", [])}
        self.assertEqual({"jithendar-com", "jithendar-com-worker"}, loads)
        self.assertLessEqual(loads, may)


class Manager(unittest.TestCase):
    def test_it_may_only_handle_jobs_and_read_pods_in_this_namespace(self) -> None:
        role = one(ACCESS, "Role", "flow-run-manager")
        self.assertEqual("jithendar", role["metadata"]["namespace"])
        self.assertEqual(
            [(["batch"], ["jobs"], ["create", "get", "list", "delete"]), ([""], ["pods"], ["get", "list"])],
            [(r["apiGroups"], r["resources"], r["verbs"]) for r in role["rules"]],
        )
        binding = one(ACCESS, "RoleBinding", "flow-run-manager")
        self.assertEqual([{"kind": "ServiceAccount", "name": "seo-agent-manager", "namespace": "jithendar"}], binding["subjects"])
        self.assertEqual("seo-agent-manager", MANAGER["spec"]["serviceAccountName"])

    def test_its_configuration_points_at_what_is_mounted(self) -> None:
        container = MANAGER["spec"]["containers"][0]
        mounts = {m["name"]: m["mountPath"] for m in container["volumeMounts"]}
        self.assertEqual("kubernetes", CONFIG["FLOW_EXECUTION"])
        self.assertEqual("jithendar", CONFIG["FLOW_RUNS_NAMESPACE"])
        self.assertEqual(mounts["config"], CONFIG["FLOW_ENV_DIR"])
        self.assertEqual(f"{mounts['job']}/job.yaml", CONFIG["FLOW_JOB_TEMPLATE"])

    def test_the_configuration_passed_to_run_pods_holds_no_secret(self) -> None:
        secret = re.compile(r"(_API_KEY|_PASSWORD|_SECRET|DATABASE_URL|_CALLBACK_TOKEN|_BEARER_TOKEN|_SETTINGS_KEY)$|^SEO_AGENT_TOKEN$")
        self.assertEqual([], [k for k in CONFIG if secret.search(k)])


class RunPod(unittest.TestCase):
    def test_it_is_the_runner_with_nothing_to_spare(self) -> None:
        spec, container = POD["spec"], POD["spec"]["containers"][0]
        self.assertEqual("flow", container["name"])
        manager = MANAGER["spec"]["containers"][0]["image"]
        # The manager's repository, at the manager's own build (never :latest, which a release moves at any time).
        self.assertEqual(manager.rsplit(":", 1)[0] + ":sha-{build}", container["image"])
        self.assertIn("moks-cms-runner", container["image"])
        self.assertEqual(["python", "-m", "app.runner"], container["command"])
        self.assertEqual("flow-runner", spec["serviceAccountName"])
        self.assertTrue(spec["securityContext"]["runAsNonRoot"])
        self.assertEqual("RuntimeDefault", spec["securityContext"]["seccompProfile"]["type"])
        self.assertEqual({"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}}, container["securityContext"])
        self.assertTrue(container["resources"]["requests"] and container["resources"]["limits"])
        self.assertFalse([v for v in spec["volumes"] if "hostPath" in v])

    def test_credentials_are_files_never_environment(self) -> None:
        container = POD["spec"]["containers"][0]
        self.assertNotIn("envFrom", container)
        self.assertEqual([], [e for e in container["env"] if "valueFrom" in e])
        self.assertEqual([], [v for v in POD["spec"]["volumes"] if "secret" in v])  # never a whole Secret

    def test_it_gets_only_the_keys_a_run_uses(self) -> None:
        volume = next(v for v in POD["spec"]["volumes"] if v["name"] == "secrets")
        sources = [source["secret"] for source in volume["projected"]["sources"]]
        # Every source names its keys: a source without "items" would mount the whole Secret.
        self.assertEqual(
            {
                ("postgres-db-credentials", "uri", "DATABASE_URL", False),
                ("seo-agent-env", "SEO_AGENT_CALLBACK_TOKEN", "SEO_AGENT_CALLBACK_TOKEN", False),
                ("seo-agent-env", "LITELLM_API_KEY", "LITELLM_API_KEY", False),
                ("seo-agent-env", "SEO_AGENT_SETTINGS_KEY", "SEO_AGENT_SETTINGS_KEY", True),
                ("seo-agent-db-credentials", "uri", "SEO_AGENT_DATABASE_URL", True),
                ("seo-agent-rag", "RAG_API_URL", "RAG_API_URL", True),
                ("seo-agent-rag", "RAG_BEARER_TOKEN", "RAG_BEARER_TOKEN", True),
            },
            {(s["name"], item["key"], item["path"], s.get("optional", False)) for s in sources for item in s["items"]},
        )

    def test_it_stays_out_of_the_practice_sandboxes_quota(self) -> None:
        # That ResourceQuota (scope Terminating) counts pods that have a deadline of their own; the Job carries ours.
        self.assertNotIn("activeDeadlineSeconds", POD["spec"])

    def test_the_network_gives_it_no_internet_and_no_api_server(self) -> None:
        policy = one(AGENT, "NetworkPolicy", "flow-run")["spec"]
        self.assertEqual(["Ingress", "Egress"], policy["policyTypes"])
        self.assertEqual(policy["podSelector"]["matchLabels"]["app"], POD["metadata"]["labels"]["app"])
        self.assertEqual([], [t for rule in policy["egress"] for t in rule["to"] if "ipBlock" in t])

    def test_no_policy_selects_every_pod_of_the_shared_namespace(self) -> None:
        for path in KUBERNETES.glob("*.yaml"):
            for d in documents(path.name):
                # The vCluster slots moks-lab-N (moks-cms D-302, D-325) and the Lab's namespace moks-lab (D-405,
                # lab-20-network.yaml) hold nothing else: their policies cover every pod there.
                if d.get("kind") == "NetworkPolicy" and not str(d["metadata"].get("namespace") or "").startswith("moks-lab"):
                    self.assertTrue(d["spec"]["podSelector"], f"{path.name}: {d['metadata']['name']} selects every pod")

    def test_the_worker_takes_callbacks_from_run_pods_of_this_namespace(self) -> None:
        sources = [f for rule in one(SITE, "NetworkPolicy", "jithendar-com")["spec"]["ingress"] if {"port": 9465, "protocol": "TCP"} in rule["ports"] for f in rule["from"]]
        self.assertIn({"podSelector": {"matchLabels": {"app": "flow-run"}}}, sources)


class ByHand(unittest.TestCase):
    def test_the_flow_runs_group_is_identity_and_rights_only(self) -> None:
        out = subprocess.run([str(ROOT / "scripts" / "manifests.sh"), "flow-runs"], capture_output=True, text=True, check=True)
        parsed = [d for d in yaml.safe_load_all(out.stdout) if d]
        got = [(d["kind"], d["metadata"]["name"], d["metadata"].get("namespace")) for d in parsed]
        self.assertEqual(
            [
                ("ServiceAccount", "flow-runner", "jithendar"),
                ("ServiceAccount", "seo-agent-manager", "jithendar"),
                ("Role", "flow-run-manager", "jithendar"),
                ("RoleBinding", "flow-run-manager", "jithendar"),
                ("ServiceAccount", "seo-lab-k3s-ro", "jithendar"),
                ("ClusterRole", "seo-lab-k3s-ro", None),
                ("ClusterRoleBinding", "seo-lab-k3s-ro", None),
                # flow-runs-20-moks-lab.yaml: the lab's vCluster slots (moks-cms D-302, D-325), scripts/tests/test_lab_vcluster.py
                *[
                    item
                    for ns in ("moks-lab-1", "moks-lab-2", "moks-lab-3", "moks-lab-4")
                    for item in (
                        ("Namespace", ns, None),
                        ("ServiceAccount", "lab-vcluster", ns),
                        ("ServiceAccount", "lab-vcluster-workload", ns),
                        ("Role", "lab-vcluster", ns),
                        ("RoleBinding", "lab-vcluster", ns),
                        ("Role", "seo-agent-vcluster", ns),
                        ("RoleBinding", "seo-agent-vcluster", ns),
                        ("ResourceQuota", "lab-vclusters", ns),
                        ("LimitRange", "lab-vclusters", ns),
                        ("NetworkPolicy", "lab-vclusters", ns),
                        ("NetworkPolicy", "lab-vcluster-api", ns),
                        ("NetworkPolicy", "lab-vcluster-kube-api", ns),
                    )
                ],
            ],
            got,
        )
        lab_role = next(d for d in parsed if d["kind"] == "ClusterRole" and d["metadata"]["name"] == "seo-lab-k3s-ro")
        for rule in lab_role["rules"]:
            self.assertTrue(set(rule["verbs"]) <= {"get", "list"})
            self.assertFalse(set(rule["resources"]) & {"secrets", "configmaps", "pods/exec", "pods/portforward", "pods/attach"})


if __name__ == "__main__":
    unittest.main()
