"""What CI applies (scripts/ci-app-manifests.py) and what its ServiceAccount may do (kubernetes/85-ci-applier.yaml)
stay in step.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

A kind in the script's lists without the Role's verbs fails the deploy's server-side dry run ("forbidden"); a Role
rule without the kind in the lists is a permission nobody uses. Reads the files only, no cluster.
"""
from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ci-app-manifests.py"
APPLY_VERBS = {"get", "list", "watch", "create", "patch", "update"}

spec = importlib.util.spec_from_file_location("ci_app_manifests", SCRIPT)
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


def plural(kind: str) -> str:
    k = kind.lower()
    if k.endswith("y"):
        return k[:-1] + "ies"
    if k.endswith("s"):
        return k + "es"
    return k + "s"


def role_rules() -> list[dict]:
    docs = yaml.safe_load_all((ROOT / "kubernetes" / "85-ci-applier.yaml").read_text())
    role = next(d for d in docs if d and d["kind"] == "Role" and d["metadata"]["name"] == "github-ci-applier")
    return role["rules"]


def allowed(group: str, resource: str) -> set[str]:
    verbs: set[str] = set()
    for rule in role_rules():
        if group in rule["apiGroups"] and resource in rule["resources"]:
            verbs |= set(rule["verbs"])
    return verbs


def select(objects: list[dict], *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *flags], input=yaml.safe_dump_all(objects),
                          capture_output=True, text=True, check=False)


class RoleCoversAppliedKinds(unittest.TestCase):
    def test_every_applied_kind_has_the_apply_verbs(self):
        for group, kind in sorted(ci.APPLY | ci.APPLY_ALL):
            if (group, kind) == ("", "Namespace"):
                continue  # the ClusterRole in the same file, namespace jithendar only
            with self.subTest(kind=kind):
                self.assertLessEqual(APPLY_VERBS, allowed(group, plural(kind)), f"{kind}: Role github-ci-applier lacks verbs")

    def test_scaled_objects_are_applied_and_their_hpas_only_read(self):
        self.assertIn(("keda.sh", "ScaledObject"), ci.APPLY)
        self.assertEqual({"get", "list", "watch"}, allowed("autoscaling", "horizontalpodautoscalers"))

    def test_trigger_authentications_stay_a_decision(self):
        """They read Secrets: in neither list, so one in a manifest stops the deploy until someone decides."""
        kinds = ci.APPLY | ci.APPLY_ALL | ci.MANUAL
        self.assertNotIn(("keda.sh", "TriggerAuthentication"), kinds)
        self.assertNotIn(("keda.sh", "ClusterTriggerAuthentication"), kinds)
        self.assertFalse(allowed("keda.sh", "triggerauthentications"))


class Selection(unittest.TestCase):
    def test_a_scaled_object_in_jithendar_is_applied(self):
        so = {"apiVersion": "keda.sh/v1alpha1", "kind": "ScaledObject", "metadata": {"name": "web", "namespace": "jithendar"}}
        out = select([so], "--all")
        self.assertEqual(0, out.returncode, out.stderr)
        self.assertEqual([so], [d for d in yaml.safe_load_all(io.StringIO(out.stdout)) if d])

    def test_a_scaled_object_elsewhere_stops_the_run(self):
        so = {"apiVersion": "keda.sh/v1alpha1", "kind": "ScaledObject", "metadata": {"name": "web", "namespace": "other"}}
        self.assertEqual(2, select([so], "--all").returncode)

    def test_a_scaled_object_left_set_me_waits_for_the_owner_and_the_rest_is_applied(self):
        so = {"apiVersion": "keda.sh/v1alpha1", "kind": "ScaledObject", "metadata": {"name": "web", "namespace": "jithendar"},
              "spec": {"maxReplicaCount": "SET-ME", "triggers": [{"type": "cpu", "metadata": {"value": "SET-ME"}}]}}
        deployment = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "web", "namespace": "jithendar"}}
        out = select([deployment, so], "--all")
        self.assertEqual(0, out.returncode, out.stderr)
        self.assertIn("::warning::ScaledObject jithendar/web not applied: spec.maxReplicaCount is SET-ME", out.stderr)
        self.assertIn("::warning::ScaledObject jithendar/web not applied: spec.triggers[0].metadata.value is SET-ME", out.stderr)
        self.assertEqual([deployment], [d for d in yaml.safe_load_all(io.StringIO(out.stdout)) if d])

    def test_a_scaled_object_left_set_me_elsewhere_still_stops_the_run(self):
        so = {"apiVersion": "keda.sh/v1alpha1", "kind": "ScaledObject", "metadata": {"name": "web", "namespace": "other"},
              "spec": {"maxReplicaCount": "SET-ME"}}
        self.assertEqual(2, select([so], "--all").returncode)

    def test_a_value_left_set_me_in_another_kind_stops_the_run_and_is_named(self):
        cm = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "c", "namespace": "jithendar"},
              "data": {"POOL_MAX": "SET-ME"}}
        out = select([cm], "--all")
        self.assertEqual(2, out.returncode)
        self.assertIn("ConfigMap jithendar/c: data.POOL_MAX is SET-ME", out.stderr)
        self.assertEqual("", out.stdout)  # nothing selected, so nothing is applied

    def test_only_applied_kinds_wait_for_the_owner(self):
        self.assertLessEqual(ci.WAIT_FOR_OWNER, ci.APPLY)

    def test_set_me_inside_a_longer_string_is_not_a_placeholder(self):
        cm = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "c", "namespace": "jithendar"},
              "data": {"note": "replace SET-ME values first"}}
        self.assertEqual(0, select([cm], "--all").returncode)

    def test_a_trigger_authentication_stops_the_run(self):
        ta = {"apiVersion": "keda.sh/v1alpha1", "kind": "TriggerAuthentication", "metadata": {"name": "x", "namespace": "jithendar"}}
        self.assertEqual(2, select([ta], "--all").returncode)


if __name__ == "__main__":
    unittest.main()


class FlowDispatcherCronJob(unittest.TestCase):
    """2026-12-01: the move to Contabo left the flow dispatcher behind (CI never applied CronJobs) and no scheduled flow
    ran for 16 hours. CI now applies that one CronJob, by namespace and name, and no other."""

    @staticmethod
    def cronjob(name: str, namespace: str = "jithendar") -> dict:
        return {"apiVersion": "batch/v1", "kind": "CronJob", "metadata": {"name": name, "namespace": namespace}, "spec": {"schedule": "* * * * *"}}

    def applied(self, *flags: str, objects: list[dict]) -> list[str]:
        r = select(objects, *flags)
        self.assertEqual(0, r.returncode, r.stderr)
        return [d["metadata"]["name"] for d in yaml.safe_load_all(r.stdout) if d]

    def test_only_the_dispatcher_is_applied(self):
        objects = [self.cronjob("seo-flow-dispatcher"), self.cronjob("seo-agent-reindex"), self.cronjob("seo-flow-dispatcher", "other")]
        # Another CronJob, or the same name in another namespace, stays a person's (listed as manual, not an error).
        self.assertEqual(["seo-flow-dispatcher"], self.applied(objects=objects))
        manual = select(objects).stderr.split("a person applies these", 1)[1]
        self.assertIn("CronJob jithendar/seo-agent-reindex", manual)
        self.assertIn("CronJob other/seo-flow-dispatcher", manual)
        self.assertEqual([], self.applied("--all", objects=objects[:1]))  # the site group never carries it

    def test_the_rendered_seo_agent_group_carries_it(self):
        rendered = subprocess.run(["bash", str(ROOT / "scripts" / "manifests.sh"), "seo-agent"], capture_output=True, text=True, check=True, cwd=ROOT).stdout
        self.assertIn("seo-flow-dispatcher", self.applied(objects=[d for d in yaml.safe_load_all(rendered) if d]))

    def test_the_role_lets_ci_manage_cronjobs(self):
        self.assertTrue(ci.CI_CRONJOBS)
        self.assertLessEqual(APPLY_VERBS, allowed("batch", "cronjobs"))
