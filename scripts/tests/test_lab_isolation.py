"""The Lab's isolation on worker-4 (moks-cms D-440, which replaces D-405; Jira KAN-188, KAN-191): kubernetes/lab-*.yaml.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

No cluster here. Three kinds of check:
  - the manifests themselves: the group, the identities and their RBAC, quotas, network rules, admission policies;
  - a reference model of those rules (RBAC grants, then the admission policies as their messages describe them) run
    over the synthetic cases in fixtures/lab-isolation/cases.yaml, which scripts/lab-isolation-verify.sh runs against
    the real API server once the group is applied. The model is not CEL: it pins what each case is meant to prove, and
    that every case's expected refusal is a message the policies really carry;
  - what seo-agent's Lab Job templates must change before Phase 20 (KAN-193) can start them in moks-lab.
"""
from __future__ import annotations

import copy
import functools
import importlib.util
import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
KUBERNETES = ROOT / "kubernetes"
_spec = importlib.util.spec_from_file_location("lab_isolation_cases", ROOT / "scripts" / "lab-isolation-cases.py")
CASES_SCRIPT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CASES_SCRIPT)
CASES = CASES_SCRIPT.load()
NS = "moks-lab"
LAB_FILES = sorted(p.name for p in KUBERNETES.glob("lab-*.yaml"))
GROUP_PREFIXES = ("seo-agent-", "flow-runs-", "lab-")
# D-440: worker-4 by its hostname label and the GUI capability label; no Lab taint and no Lab toleration.
NODE_LABELS = {"kubernetes.io/hostname": "worker-4", "moks.io/gui": "true"}
DEFAULT_TOLERATIONS = ("node.kubernetes.io/not-ready", "node.kubernetes.io/unreachable")
# The Lab Job pods seo-agent starts in jithendar until Phase 20 (seo-agent-40-seo-agent.yaml, seo-agent-lab-jobs).
JITHENDAR_LAB_APPS = ("seo-lab-sandbox", "seo-lab-k3s-ro", "seo-lab-research")
# The large run size (moks-cms D-288), as in test_lab_vcluster.py.
LARGE = {"cpu": "2", "memory": "2Gi"}
IDENTITIES = {
    "operator": ("ServiceAccount", NS, "moks-lab-operator"),
    "reader": ("ServiceAccount", NS, "moks-lab-reader"),
    "executor": ("ServiceAccount", NS, "moks-lab-executor"),
    "agent": ("ServiceAccount", "jithendar", "seo-agent-manager"),
}


def documents(*names: str) -> list[dict]:
    return [d for n in names for d in yaml.safe_load_all((KUBERNETES / n).read_text(encoding="utf-8")) if isinstance(d, dict)]


@functools.cache
def every_document() -> list[dict]:
    return documents(*sorted(p.name for p in KUBERNETES.glob("*.yaml") if p.name != "kustomization.yaml"))


LAB = documents(*LAB_FILES)


def one(kind: str, name: str, docs: list[dict] | None = None) -> dict:
    found = [d for d in (docs or LAB) if d["kind"] == kind and d["metadata"]["name"] == name]
    assert len(found) == 1, f"{kind} {name}: {len(found)} found"
    return found[0]


POLICIES = {d["metadata"]["name"]: d for d in LAB if d["kind"] == "ValidatingAdmissionPolicy"}
BINDINGS = {d["spec"]["policyName"]: d for d in LAB if d["kind"] == "ValidatingAdmissionPolicyBinding"}


def message(policy: str, phrase: str) -> str:
    """The one message of `policy` that contains `phrase`: the model reports the policies' own words."""
    found = [v["message"] for v in POLICIES[policy]["spec"]["validations"] if phrase in v["message"]]
    assert len(found) == 1, f"{policy}: {len(found)} messages contain {phrase!r}"
    return found[0]


def quantity(q: object) -> float:
    q = str(q)
    for suffix, factor in {"m": 1e-3, "Ki": 2**10, "Mi": 2**20, "Gi": 2**30}.items():
        if q.endswith(suffix):
            return float(q[: -len(suffix)]) * factor
    return float(q)


# ---- RBAC model: grants from the Roles and bindings in this repository.

@functools.cache
def rbac_documents() -> list[dict]:
    return [d for d in every_document() if d.get("apiVersion", "").startswith("rbac.authorization.k8s.io/")]


def can(identity: str, verb: str, resource: str, subresource: str = "", name: str = "", namespace: str = "") -> bool:
    kind, sa_ns, sa_name = IDENTITIES[identity]
    resource, _, group = resource.partition(".")
    wanted = f"{resource}/{subresource}" if subresource else resource
    docs = rbac_documents()
    roles = {(d["kind"], d["metadata"].get("namespace"), d["metadata"]["name"]): d for d in docs if d["kind"] in ("Role", "ClusterRole")}
    for b in docs:
        if b["kind"] not in ("RoleBinding", "ClusterRoleBinding"):
            continue
        if not any(s.get("kind") == kind and s.get("namespace") == sa_ns and s.get("name") == sa_name for s in b.get("subjects") or []):
            continue
        scope = b["metadata"].get("namespace")  # None: every namespace
        if scope is not None and scope != namespace:
            continue
        ref = b["roleRef"]
        role = roles.get((ref["kind"], scope if ref["kind"] == "Role" else None, ref["name"]))
        for rule in (role or {}).get("rules") or []:
            if not ({"*", group} & set(rule.get("apiGroups") or [])):
                continue
            if not ({"*", wanted} & set(rule.get("resources") or [])):
                continue
            if not ({"*", verb} & set(rule.get("verbs") or [])):
                continue
            if rule.get("resourceNames") and name not in rule["resourceNames"]:
                continue
            return True
    return False


# ---- Admission model: what kubernetes/lab-30-admission.yaml refuses, in its own messages.

def pod_spec(obj: dict) -> tuple[dict, dict]:
    if obj["kind"] == "Pod":
        return obj["metadata"], obj["spec"]
    template = obj["spec"]["template"]
    return template.get("metadata") or {}, template["spec"]


def lab_pod_refusals(obj: dict, operation: str = "CREATE") -> list[str]:
    """moks-lab-pods, for an object in moks-lab."""
    m = lambda phrase: message("moks-lab-pods", phrase)  # noqa: E731
    if obj["kind"] not in ("Pod", "Job", "Deployment", "ReplicaSet"):
        return [m("no CronJobs")]
    meta, spec = pod_spec(obj)
    labels = meta.get("labels") or {}
    role, gui = labels.get("moks.io/lab-role", ""), labels.get("moks.io/gui") == "true"
    sa = spec.get("serviceAccountName", "")
    containers = spec["containers"] + (spec.get("initContainers") or [])
    sc = lambda c: c.get("securityContext") or {}  # noqa: E731
    out = []
    if spec.get("ephemeralContainers"):
        out.append(m("No ephemeral containers"))
    if not ((role, sa) in (("executor", "moks-lab-executor"), ("reader", "moks-lab-reader")) and spec.get("serviceAccount", sa) == sa):
        out.append(m("runs as moks-lab-executor"))
    if role != "reader" and spec.get("automountServiceAccountToken") is not False:
        out.append(m("automountServiceAccountToken: false"))
    if role == "reader" and gui:
        out.append(m("never a GUI pod"))

    def allowed_volume(v: dict) -> bool:
        if "emptyDir" in v or "downwardAPI" in v:
            return True
        sources = (v.get("projected") or {}).get("sources")
        return bool(role == "reader" and v["name"].startswith("kube-api-access-") and sources is not None and all(
            "serviceAccountToken" in s or "downwardAPI" in s or (s.get("configMap") or {}).get("name") == "kube-root-ca.crt" for s in sources))

    volumes = spec.get("volumes") or []
    if not all(allowed_volume(v) for v in volumes):
        out.append(m("mount only emptyDir and downwardAPI"))
    if any("hostPath" in v for v in volumes):
        out.append(m("No hostPath volumes"))
    if any("envFrom" in c or any("secretKeyRef" in (e.get("valueFrom") or {}) or "configMapKeyRef" in (e.get("valueFrom") or {}) for e in c.get("env") or []) for c in containers):
        out.append(m("read no Secret or ConfigMap into their environment"))
    if spec.get("imagePullSecrets"):
        out.append(m("no image pull Secret"))
    if any(sc(c).get("privileged") for c in containers):
        out.append(m("No privileged containers"))
    if not all(sc(c).get("allowPrivilegeEscalation") is False and "ALL" in ((sc(c).get("capabilities") or {}).get("drop") or [])
               and not (sc(c).get("capabilities") or {}).get("add") and sc(c).get("procMount", "Default") == "Default" for c in containers):
        out.append(m("drop ALL capabilities, add none"))
    psc = spec.get("securityContext") or {}
    if not (psc.get("runAsNonRoot") is True and psc.get("runAsUser") != 0 and all(sc(c).get("runAsNonRoot", True) and sc(c).get("runAsUser") != 0 for c in containers)):
        out.append(m("run as non-root"))
    ok_seccomp = ("RuntimeDefault", "Localhost")
    if not ((psc.get("seccompProfile") or {}).get("type") in ok_seccomp and all((sc(c).get("seccompProfile") or {"type": "RuntimeDefault"})["type"] in ok_seccomp for c in containers)):
        out.append(m("never Unconfined"))
    annotations = meta.get("annotations") or {}
    if ((psc.get("appArmorProfile") or {}).get("type") == "Unconfined" or any((sc(c).get("appArmorProfile") or {}).get("type") == "Unconfined" for c in containers)
            or any(k.startswith("container.apparmor.security.beta.kubernetes.io/") and v == "unconfined" for k, v in annotations.items())):
        out.append(m("No Unconfined AppArmor"))
    if psc.get("sysctls"):
        out.append(m("set no sysctls"))
    if spec.get("hostNetwork") or spec.get("hostPID") or spec.get("hostIPC") or any(p.get("hostPort") for c in containers for p in c.get("ports") or []):
        out.append(m("no host network, PID or IPC"))
    if spec.get("runtimeClassName"):
        out.append(m("default runtime class"))
    selector = spec.get("nodeSelector") or {}
    if not all(selector.get(k) == v for k, v in NODE_LABELS.items()):
        out.append(m("select kubernetes.io/hostname=worker-4"))
    tolerations = spec.get("tolerations") or []
    if not all(t.get("key") in DEFAULT_TOLERATIONS for t in tolerations):
        out.append(m("no Lab or wildcard toleration"))
    if spec.get("nodeName") and not (obj["kind"] == "Pod" and operation == "UPDATE"):
        out.append(m("no nodeName"))
    if spec.get("priorityClassName") != ("moks-lab-gui" if gui else "moks-lab-batch"):
        out.append(m("take PriorityClass moks-lab-gui"))
    if obj["kind"] == "Pod" and not all({"cpu", "memory"} <= set(((c.get("resources") or {}).get("limits") or {})) for c in containers):
        out.append(m("CPU and memory limits"))
    return out


def jithendar_lab_pod_refusals(pod: dict) -> list[str]:
    """moks-lab-jithendar-pods, for a new Pod in jithendar (after the sidecar injector): [] when it does not match."""
    labels = pod["metadata"].get("labels") or {}
    app = labels.get("app")
    if app not in JITHENDAR_LAB_APPS:
        return []
    m = lambda phrase: message("moks-lab-jithendar-pods", phrase)  # noqa: E731
    spec = pod["spec"]
    containers = list(spec.get("containers") or []) + list(spec.get("initContainers") or [])
    out = []
    selector = spec.get("nodeSelector") or {}
    if any(selector.get(k) != v for k, v in NODE_LABELS.items()):
        out.append(m("run on worker-4 only"))
    if spec.get("nodeName"):
        out.append(m("placed by the scheduler"))
    if any(t.get("key") not in DEFAULT_TOLERATIONS for t in spec.get("tolerations") or []):
        out.append(m("tolerate only the default"))
    sa = spec.get("serviceAccountName", "")
    if not ((app == "seo-lab-k3s-ro" and sa == "seo-lab-k3s-ro") or
            (app != "seo-lab-k3s-ro" and sa == "flow-runner" and spec.get("automountServiceAccountToken") is False)):
        out.append(m("run as seo-lab-k3s-ro"))
    if (spec.get("hostNetwork") or spec.get("hostPID") or spec.get("hostIPC")
            or any(p.get("hostPort") for c in containers for p in c.get("ports") or [])
            or any("hostPath" in v for v in spec.get("volumes") or [])):
        out.append(m("use no host network"))
    for c in containers:
        sc = c.get("securityContext")
        caps = (sc or {}).get("capabilities") or {}
        base = sc is not None and not sc.get("privileged") and "ALL" in (caps.get("drop") or [])
        plain = sc is not None and sc.get("allowPrivilegeEscalation") is False and not caps.get("add")
        build = (sc is not None and app == "seo-lab-sandbox" and c["name"] == "buildkitd" and sc.get("runAsNonRoot") is True
                 and sc.get("runAsUser") not in (None, 0) and set(caps.get("add") or []) <= {"SETUID", "SETGID"})
        if not (base and (plain or build)):
            out.append(m("are not privileged"))
            break
    psc = spec.get("securityContext") or {}
    if not (psc.get("runAsNonRoot") is True and psc.get("runAsUser") != 0
            and all((c.get("securityContext") or {}).get("runAsUser") != 0 for c in containers)):
        out.append(m("run as non-root"))
    return out


def admission(obj: dict, identity: str | None) -> tuple[list[str], list[str]]:
    """(refusals, warnings) of the policies for a CREATE of `obj` by `identity` (None: an admin)."""
    ns = obj["metadata"].get("namespace", "")
    refused, warned = [], []
    group = obj["apiVersion"].rpartition("/")[0] if "/" in obj["apiVersion"] else ""
    if identity is not None:
        name = IDENTITIES[identity][2]
        im = lambda phrase: message("moks-lab-identities", phrase)  # noqa: E731
        plural = obj["kind"].lower() + "s"
        if group == "rbac.authorization.k8s.io":
            refused.append(im("change no RBAC"))
        if group == "" and plural in ("secrets", "configmaps", "serviceaccounts"):
            refused.append(im("touch no Secret"))
        if name != "moks-lab-operator":
            refused.append(im("Only moks-lab-operator writes"))
        if ns != NS:
            refused.append(im("write in namespace moks-lab only"))
        if (group, plural) not in (("batch", "jobs"), ("apps", "deployments"), ("", "services")):
            refused.append(im("makes Jobs, Deployments and Services only"))
        if plural == "services" and (obj["spec"].get("type", "ClusterIP") != "ClusterIP" or obj["spec"].get("externalIPs")):
            refused.append(im("are ClusterIP"))
    if ns == NS and obj["kind"] in ("Pod", "Job", "CronJob", "Deployment", "ReplicaSet", "StatefulSet", "DaemonSet"):
        refused += lab_pod_refusals(obj)
    if ns == "jithendar" and obj["kind"] == "Pod":
        refused += jithendar_lab_pod_refusals(obj)
    if ns == NS and obj["kind"] in ("Role", "RoleBinding") and obj["metadata"]["name"] not in ("moks-lab-operator", "moks-lab-token-requester"):
        refused.append(message("moks-lab-rbac", "only the reviewed Roles"))
    if obj["kind"] in ("RoleBinding", "ClusterRoleBinding") and any(
            (s.get("kind") == "ServiceAccount" and s.get("namespace") == NS) or (s.get("kind") == "Group" and s.get("name") == f"system:serviceaccounts:{NS}")
            for s in obj.get("subjects") or []):
        reviewed = {("ClusterRoleBinding", None, "moks-lab-reader"), ("RoleBinding", NS, "moks-lab-operator")}
        if (obj["kind"], obj["metadata"].get("namespace"), obj["metadata"]["name"]) not in reviewed:
            refused.append(message("moks-lab-rbac-subjects", "Lab identities are bound only by"))
    return refused, warned


def render(case: dict) -> dict:
    return CASES_SCRIPT.render(case, CASES)


def submit(case: dict) -> tuple[list[str], list[str]]:
    """RBAC first (the API server refuses before admission), then admission."""
    obj = render(case)
    identity = None if case["as"] == "admin" else case["as"]
    if identity is not None:
        group = obj["apiVersion"].rpartition("/")[0] if "/" in obj["apiVersion"] else ""
        resource = obj["kind"].lower() + "s" + (f".{group}" if group else "")
        if not can(identity, "create", resource, namespace=obj["metadata"].get("namespace", "")):
            return [f"User cannot create resource {resource}"], []
    return admission(obj, identity)


# ---- Tests


class Group(unittest.TestCase):
    def test_the_lab_group_prints_every_lab_file_and_nothing_else(self) -> None:
        out = subprocess.run([str(ROOT / "scripts" / "manifests.sh"), "lab"], capture_output=True, text=True, check=True).stdout
        sources = re.findall(r"^# Source: kubernetes/(\S+)$", out, re.M)
        self.assertEqual(LAB_FILES, sources)
        self.assertEqual(["lab-10-moks-lab.yaml", "lab-20-network.yaml", "lab-30-admission.yaml"], LAB_FILES)

    def test_every_manifest_belongs_to_exactly_one_group_and_ci_never_applies_this_one(self) -> None:
        kustomization = yaml.safe_load((KUBERNETES / "kustomization.yaml").read_text(encoding="utf-8"))
        site = set(kustomization["resources"])
        for path in KUBERNETES.glob("*.yaml"):
            if path.name == "kustomization.yaml":
                continue
            groups = [path.name in site] + [path.name.startswith(p) for p in GROUP_PREFIXES]
            self.assertEqual(1, sum(groups), path.name)
        self.assertFalse(site & set(LAB_FILES), "the lab group is applied by a person, never by the site deploy")

    def test_every_document_parses_and_is_named(self) -> None:
        for d in LAB:
            self.assertIn("kind", d)
            self.assertTrue(d["metadata"]["name"])
            self.assertEqual("jithendar-com", (d["metadata"].get("labels") or {}).get("app.kubernetes.io/part-of", "jithendar-com"))

    def test_nothing_in_it_names_a_secret_value_or_a_personal_machine(self) -> None:
        text = "".join((KUBERNETES / n).read_text(encoding="utf-8") for n in LAB_FILES)
        self.assertNotIn("kind: Secret", text)
        self.assertNotIn("linux-lab.", text)  # no host name of the desktop VPS, only the node's role
        # The only address is the API server's, the one seo-agent-40 already names.
        api = one("NetworkPolicy", "seo-lab-k3s-ro-kube-api", documents("seo-agent-40-seo-agent.yaml"))["spec"]["egress"][0]["to"][0]["ipBlock"]["cidr"]
        self.assertEqual({api.split("/")[0]}, set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text)))


class Namespace(unittest.TestCase):
    def test_it_is_restricted_and_not_meshed(self) -> None:
        labels = one("Namespace", NS)["metadata"]["labels"]
        self.assertEqual("restricted", labels["pod-security.kubernetes.io/enforce"])
        self.assertEqual("disabled", labels["istio-injection"])

    def test_the_vcluster_slots_are_other_namespaces(self) -> None:
        self.assertNotIn(NS, [d["metadata"]["name"] for d in documents("flow-runs-20-moks-lab.yaml") if d["kind"] == "Namespace"])


class Identities(unittest.TestCase):
    def test_no_lab_serviceaccount_mounts_a_token_by_default(self) -> None:
        sas = {d["metadata"]["name"]: d for d in LAB if d["kind"] == "ServiceAccount"}
        self.assertEqual({"default", "moks-lab-executor", "moks-lab-reader", "moks-lab-operator"}, set(sas))
        for name, sa in sas.items():
            self.assertIs(False, sa["automountServiceAccountToken"], name)

    def test_only_the_reviewed_bindings_name_a_lab_identity_anywhere_in_this_repository(self) -> None:
        found = set()
        for b in rbac_documents():
            if b["kind"] in ("RoleBinding", "ClusterRoleBinding") and any(
                    s.get("namespace") == NS or s.get("name", "").startswith((f"system:serviceaccount:{NS}:", f"system:serviceaccounts:{NS}"))
                    for s in b.get("subjects") or []):
                found.add((b["kind"], b["metadata"].get("namespace"), b["metadata"]["name"], b["roleRef"]["name"], tuple(s["name"] for s in b["subjects"])))
        self.assertEqual({
            ("ClusterRoleBinding", None, "moks-lab-reader", "moks-lab-reader", ("moks-lab-reader",)),
            ("RoleBinding", NS, "moks-lab-operator", "moks-lab-operator", ("moks-lab-operator",)),
        }, found)

    def test_no_lab_rule_impersonates_escalates_binds_or_uses_a_wildcard_verb(self) -> None:
        for d in LAB:
            for rule in d.get("rules") or []:
                self.assertFalse({"*", "impersonate", "escalate", "bind", "approve", "sign"} & set(rule["verbs"]), d["metadata"]["name"])

    def test_the_reader_reads_an_allowlist_and_never_secrets_configmaps_logs_or_subresources(self) -> None:
        reader = one("ClusterRole", "moks-lab-reader")
        pairs = set()
        for rule in reader["rules"]:
            self.assertEqual(["get", "list"], rule["verbs"])
            self.assertNotIn("resourceNames", rule)
            for g in rule["apiGroups"]:
                for r in rule["resources"]:
                    self.assertNotIn("/", r)
                    self.assertTrue(r != "*" or g == "constraints.gatekeeper.sh", (g, r))
                    pairs.add((g, r))
        for forbidden in [("", "secrets"), ("", "configmaps"), ("", "serviceaccounts"), ("keda.sh", "triggerauthentications"),
                          ("keda.sh", "clustertriggerauthentications"), ("helm.cattle.io", "helmcharts"), ("helm.cattle.io", "helmchartconfigs"),
                          ("barmancloud.cnpg.io", "objectstores")]:
            self.assertNotIn(forbidden, pairs)
            self.assertNotIn("*", {g for g, _ in pairs})
        # It extends the k3s-ro runner's allowlist (flow-runs-10-access.yaml), which stays as it is for today's Jobs.
        k3s_ro = one("ClusterRole", "seo-lab-k3s-ro", documents("flow-runs-10-access.yaml"))
        old = {(g, r) for rule in k3s_ro["rules"] for g in rule["apiGroups"] for r in rule["resources"]}
        self.assertLessEqual(old, pairs)

    def test_the_operator_writes_approved_workloads_and_services_in_moks_lab_only(self) -> None:
        role = one("Role", "moks-lab-operator")
        self.assertEqual(NS, role["metadata"]["namespace"])
        writes = {(g, r) for rule in role["rules"] if set(rule["verbs"]) & {"create", "update", "patch", "delete", "deletecollection"}
                  for g in rule["apiGroups"] for r in rule["resources"]}
        self.assertEqual({("batch", "jobs"), ("apps", "deployments"), ("", "services")}, writes)
        reads = {r for rule in role["rules"] for r in rule["resources"]}
        self.assertFalse(reads & {"secrets", "configmaps", "serviceaccounts", "serviceaccounts/token", "pods/exec", "pods/attach",
                                  "pods/portforward", "pods/ephemeralcontainers", "*"})

    def test_the_agent_may_request_tokens_for_the_operator_and_the_reader_only(self) -> None:
        role = one("Role", "moks-lab-token-requester")
        self.assertEqual([{"apiGroups": [""], "resources": ["serviceaccounts/token"], "resourceNames": ["moks-lab-operator", "moks-lab-reader"], "verbs": ["create"]}], role["rules"])
        binding = one("RoleBinding", "moks-lab-token-requester")
        self.assertEqual([{"kind": "ServiceAccount", "name": "seo-agent-manager", "namespace": "jithendar"}], binding["subjects"])

    def test_every_grant_the_verify_script_checks(self) -> None:
        for identity, allowed, verb, resource, subresource, name, namespace in CASES["can_i"]:
            with self.subTest(identity=identity, verb=verb, resource=resource, subresource=subresource, namespace=namespace):
                self.assertEqual(allowed, can(identity, verb, resource, subresource, name, namespace))


class Capacity(unittest.TestCase):
    def test_one_large_run_fits_and_nothing_bigger_than_one_is_admitted(self) -> None:
        limits = one("LimitRange", NS)["spec"]["limits"][0]
        self.assertEqual(LARGE, {k: limits["max"][k] for k in LARGE})
        hard = one("ResourceQuota", NS)["spec"]["hard"]
        for k, v in LARGE.items():
            self.assertGreaterEqual(quantity(hard[f"limits.{k}"]), quantity(v))
        self.assertGreaterEqual(quantity(hard["limits.ephemeral-storage"]), quantity(limits["default"]["ephemeral-storage"]))

    def test_no_secret_no_claim_no_nodeport_and_only_the_root_ca_configmap(self) -> None:
        hard = one("ResourceQuota", NS)["spec"]["hard"]
        for key in ("secrets", "persistentvolumeclaims", "requests.storage", "services.nodeports", "services.loadbalancers"):
            self.assertEqual("0", hard[key], key)
        self.assertEqual("1", hard["configmaps"])

    def test_at_most_one_gui_pod(self) -> None:
        quota = one("ResourceQuota", "moks-lab-gui")["spec"]
        self.assertEqual({"pods": "1"}, quota["hard"])
        self.assertEqual([{"scopeName": "PriorityClass", "operator": "In", "values": ["moks-lab-gui"]}], quota["scopeSelector"]["matchExpressions"])
        for name in ("moks-lab-gui", "moks-lab-batch"):
            pc = one("PriorityClass", name)
            self.assertEqual("Never", pc["preemptionPolicy"])
            self.assertFalse(pc["globalDefault"])


class Network(unittest.TestCase):
    POLICIES = [d for d in LAB if d["kind"] == "NetworkPolicy"]

    def test_everything_is_denied_first(self) -> None:
        deny = one("NetworkPolicy", "moks-lab-default-deny")["spec"]
        self.assertEqual({}, deny["podSelector"])
        self.assertEqual(["Ingress", "Egress"], deny["policyTypes"])
        self.assertNotIn("ingress", deny)
        self.assertNotIn("egress", deny)

    def test_no_pod_takes_traffic_in_and_every_allow_names_a_role(self) -> None:
        for p in self.POLICIES:
            self.assertEqual(NS, p["metadata"]["namespace"])
            self.assertNotIn("ingress", p["spec"], p["metadata"]["name"])
            if p["metadata"]["name"] != "moks-lab-default-deny":
                self.assertTrue(p["spec"]["podSelector"], p["metadata"]["name"])

    def test_only_the_reader_reaches_the_api_server_and_no_one_the_internet(self) -> None:
        blocks = [(p["metadata"]["name"], t["ipBlock"]["cidr"]) for p in self.POLICIES for rule in p["spec"].get("egress") or [] for t in rule["to"] if "ipBlock" in t]
        self.assertEqual(1, len(blocks))
        name, cidr = blocks[0]
        self.assertEqual("moks-lab-reader-kube-api", name)
        self.assertTrue(cidr.endswith("/32"))
        policy = one("NetworkPolicy", name)
        self.assertEqual({"moks.io/lab-role": "reader"}, policy["spec"]["podSelector"]["matchLabels"])
        self.assertEqual("true", policy["metadata"]["labels"]["kube-api-egress"])
        site = one("NetworkPolicy", "seo-lab-k3s-ro-kube-api", documents("seo-agent-40-seo-agent.yaml"))["spec"]["egress"]
        self.assertEqual(site, policy["spec"]["egress"])

    def test_the_executor_reaches_the_callback_and_the_tool_cache_only(self) -> None:
        rules = one("NetworkPolicy", "moks-lab-executor")["spec"]["egress"]
        targets = {(r["to"][0]["namespaceSelector"]["matchLabels"]["kubernetes.io/metadata.name"], r["to"][0]["podSelector"]["matchLabels"]["app"], r["ports"][0]["port"]) for r in rules}
        self.assertEqual({("jithendar", "seo-agent", 8080), ("jithendar", "lab-tool-cache", 8080)}, targets)


class AdmissionPolicies(unittest.TestCase):
    def test_the_five_policies_their_failure_policy_and_actions(self) -> None:
        expected = {
            "moks-lab-pods": ("Fail", ["Deny"]),
            "moks-lab-jithendar-pods": ("Fail", ["Deny"]),
            "moks-lab-identities": ("Fail", ["Deny"]),
            "moks-lab-rbac": ("Fail", ["Deny"]),
            "moks-lab-rbac-subjects": ("Ignore", ["Deny"]),
        }
        self.assertEqual(set(expected), set(POLICIES))
        self.assertEqual(set(expected), set(BINDINGS))
        for name, (failure, actions) in expected.items():
            self.assertEqual(failure, POLICIES[name]["spec"]["failurePolicy"], name)
            self.assertEqual(actions, BINDINGS[name]["spec"]["validationActions"], name)
            self.assertNotIn("paramRef", BINDINGS[name]["spec"], name)

    def test_the_lab_policies_reach_moks_lab_and_lab_identities_only(self) -> None:
        for name in ("moks-lab-pods", "moks-lab-rbac"):
            self.assertEqual([{"key": "kubernetes.io/metadata.name", "operator": "In", "values": [NS]}],
                             POLICIES[name]["spec"]["matchConstraints"]["namespaceSelector"]["matchExpressions"])
        self.assertEqual(["request.userInfo.username.startsWith('system:serviceaccount:moks-lab:')"],
                         [c["expression"] for c in POLICIES["moks-lab-identities"]["spec"]["matchConditions"]])
        self.assertIn("CONNECT", POLICIES["moks-lab-identities"]["spec"]["matchConstraints"]["resourceRules"][0]["operations"])

    def test_every_expression_is_balanced_and_every_rule_explains_itself(self) -> None:
        for name, policy in POLICIES.items():
            spec = policy["spec"]
            expressions = [v["expression"] for v in spec["validations"]] + [v["expression"] for v in spec.get("variables") or []] + [c["expression"] for c in spec.get("matchConditions") or []]
            for e in expressions:
                bare = re.sub(r"'[^']*'", "''", e)
                for o, c in ("()", "[]", "{}"):
                    self.assertEqual(bare.count(o), bare.count(c), f"{name}: {e}")
                self.assertNotIn('"', bare, f"{name}: CEL strings here use single quotes")
            for v in spec["validations"]:
                self.assertTrue(v.get("message"), f"{name}: {v['expression']}")
            # A variable is defined before it is used.
            defined = []
            for v in spec.get("variables") or []:
                for used in re.findall(r"variables\.(\w+)", v["expression"]):
                    self.assertIn(used, defined, f"{name}: {v['name']} uses {used}")
                defined.append(v["name"])

    def test_the_node_labels_match_the_worker_contract_and_no_lab_taint_is_left(self) -> None:
        text = "\n".join(v["expression"] for v in POLICIES["moks-lab-pods"]["spec"]["validations"])
        for key, value in NODE_LABELS.items():
            self.assertIn(f"'{key}'", text)
            self.assertIn(f"'{value}'", text)
        admission = (KUBERNETES / "lab-30-admission.yaml").read_text(encoding="utf-8")
        for old in ("'moks.io/dedicated'", "'moks.io/workload'", "'moks.io/platform'", "name: moks-lab-placement"):
            self.assertNotIn(old, admission)
        # The same selector as the Lab Manager (moks-cms seo-agent/app/execution/lab_placement.py, D-440).
        self.assertEqual({"kubernetes.io/hostname": "worker-4", "moks.io/gui": "true"}, NODE_LABELS)


class Cases(unittest.TestCase):
    def test_every_allowed_case_is_admitted(self) -> None:
        for case in CASES["allowed"]:
            with self.subTest(case["name"]):
                self.assertEqual(([], []), submit(case))

    def test_every_denied_case_is_refused_for_the_reason_it_names(self) -> None:
        names = [c["name"] for c in CASES["denied"]]
        self.assertEqual(len(names), len(set(names)))
        for case in CASES["denied"]:
            with self.subTest(case["name"]):
                refused, _ = submit(case)
                self.assertTrue(refused, "admitted")
                self.assertTrue(any(case["expect"] in r for r in refused), refused)
                if case["expect"] != "cannot":
                    self.assertTrue(any(case["expect"] in v["message"] for p in POLICIES.values() for v in p["spec"]["validations"]), case["expect"])

    def test_every_warned_case_is_admitted_with_a_warning(self) -> None:
        for case in CASES["warned"]:
            with self.subTest(case["name"]):
                refused, warned = submit(case)
                self.assertEqual([], refused)
                self.assertTrue(any(case["expect"] in w for w in warned), warned)

    def test_daemonsets_outside_moks_lab_are_not_the_labs_business_any_more(self) -> None:
        # D-440: worker-4 is an ordinary worker with no Lab taint, so a DaemonSet that tolerates every taint is neither
        # refused nor warned about by the Lab's policies (binfmt and istio-cni stay off worker-4 by their own selectors).
        ds = {"apiVersion": "apps/v1", "kind": "DaemonSet", "metadata": {"name": "node-agent", "namespace": "monitoring"},
              "spec": {"template": {"spec": {"tolerations": [{"operator": "Exists"}], "containers": [{"name": "c", "image": "x"}]}}}}
        self.assertEqual(([], []), admission(ds, None))

    def test_the_cases_cover_every_rule_of_the_lab_pod_policy(self) -> None:
        expects = {c["expect"] for c in CASES["denied"]}
        uncovered = []
        for v in POLICIES["moks-lab-pods"]["spec"]["validations"]:
            if not any(e in v["message"] for e in expects):
                uncovered.append(v["message"])
        # Rules a dry-run of a Job cannot reach (ephemeral containers, an Unconfined AppArmor profile, sysctls, the
        # runtime class, limits on a bare Pod) are covered by the model only.
        self.assertLessEqual(len(uncovered), 6, uncovered)


class JithendarLabPods(unittest.TestCase):
    """moks-lab-jithendar-pods: until Phase 20 the Lab Job pods run in jithendar, pinned to worker-4 (KAN-188 review)."""

    # What istiod injects into a jithendar pod (istio CNI: no istio-init), as on the live seo-agent pod 2026-12-17.
    SIDECARS = [
        {"name": "istio-validation", "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}, "privileged": False,
                                                         "readOnlyRootFilesystem": True, "runAsGroup": 1337, "runAsNonRoot": True, "runAsUser": 1337}},
        {"name": "istio-proxy", "restartPolicy": "Always",
         "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}, "privileged": False,
                             "readOnlyRootFilesystem": True, "runAsGroup": 1337, "runAsNonRoot": True, "runAsUser": 1337}},
    ]
    # The rootless BuildKit sidecar seo-agent adds to a sandbox run that builds an image (moks-cms lab_build.py, D-262).
    BUILDKITD = {"name": "buildkitd", "restartPolicy": "Always",
                 "securityContext": {"runAsNonRoot": True, "runAsUser": 1000, "runAsGroup": 1000, "privileged": False, "allowPrivilegeEscalation": True,
                                     "capabilities": {"drop": ["ALL"], "add": ["SETUID", "SETGID"]},
                                     "seccompProfile": {"type": "Unconfined"}, "appArmorProfile": {"type": "Unconfined"}}}

    @classmethod
    def pod(cls, template: str) -> dict:
        """The template's pod as the Lab Manager pins it (moks-cms lab_placement.py apply_placement) and istiod injects it."""
        data = one("ConfigMap", "seo-agent-lab-jobs", documents("seo-agent-40-seo-agent.yaml"))["data"]
        tmpl = yaml.safe_load(data[template])["spec"]["template"]
        spec = copy.deepcopy(tmpl["spec"])
        spec["nodeSelector"] = dict(NODE_LABELS)
        spec["initContainers"] = copy.deepcopy(cls.SIDECARS)
        spec["tolerations"] = [{"key": k, "operator": "Exists", "effect": "NoExecute", "tolerationSeconds": 300} for k in DEFAULT_TOLERATIONS]
        return {"apiVersion": "v1", "kind": "Pod", "metadata": {"name": "lab-run", "namespace": "jithendar", "labels": dict(tmpl["metadata"]["labels"])}, "spec": spec}

    def test_it_reaches_new_lab_job_pods_in_jithendar_only(self) -> None:
        spec = POLICIES["moks-lab-jithendar-pods"]["spec"]
        self.assertEqual([{"key": "kubernetes.io/metadata.name", "operator": "In", "values": ["jithendar"]}],
                         spec["matchConstraints"]["namespaceSelector"]["matchExpressions"])
        self.assertEqual([{"apiGroups": [""], "apiVersions": ["v1"], "operations": ["CREATE"], "resources": ["pods"]}],
                         spec["matchConstraints"]["resourceRules"])
        condition = spec["matchConditions"][0]["expression"]
        for app in JITHENDAR_LAB_APPS:
            self.assertIn(f"'{app}'", condition)
        # The same apps as the templates, and no site pod.
        data = one("ConfigMap", "seo-agent-lab-jobs", documents("seo-agent-40-seo-agent.yaml"))["data"]
        self.assertEqual(set(JITHENDAR_LAB_APPS), {yaml.safe_load(t)["spec"]["template"]["metadata"]["labels"]["app"] for t in data.values()})
        for d in documents("seo-agent-40-seo-agent.yaml"):
            if d["kind"] == "Deployment":
                self.assertNotIn(d["spec"]["template"]["metadata"]["labels"].get("app"), JITHENDAR_LAB_APPS)

    def test_the_node_labels_match_the_lab_managers(self) -> None:
        text = "\n".join(v["expression"] for v in POLICIES["moks-lab-jithendar-pods"]["spec"]["validations"])
        for key, value in NODE_LABELS.items():
            self.assertIn(f"'{key}'", text)
            self.assertIn(f"'{value}'", text)

    def test_the_three_templates_as_pinned_and_injected_are_admitted(self) -> None:
        for template in ("sandbox-job.yaml", "k3s-ro-job.yaml", "research-job.yaml"):
            with self.subTest(template):
                self.assertEqual(([], []), admission(self.pod(template), None))

    def test_a_sandbox_run_with_the_build_sidecar_is_admitted(self) -> None:
        pod = self.pod("sandbox-job.yaml")
        copy_init = {"name": "buildctl-copy", "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}}}
        pod["spec"]["initContainers"] += [copy_init, copy.deepcopy(self.BUILDKITD)]
        self.assertEqual([], jithendar_lab_pod_refusals(pod))

    def test_the_build_exception_is_for_a_non_root_sandbox_buildkitd_only(self) -> None:
        def refused(mutate) -> list[str]:
            pod = self.pod("sandbox-job.yaml")
            pod["spec"]["initContainers"].append(copy.deepcopy(self.BUILDKITD))
            mutate(pod)
            return jithendar_lab_pod_refusals(pod)
        reason = message("moks-lab-jithendar-pods", "are not privileged")
        build = lambda pod: pod["spec"]["initContainers"][-1]["securityContext"]  # noqa: E731
        cases = {
            "in a research pod": lambda pod: pod["metadata"]["labels"].update(app="seo-lab-research"),
            "under another name": lambda pod: pod["spec"]["initContainers"][-1].update(name="helper"),
            "as root": lambda pod: build(pod).update(runAsUser=0),
            "with NET_ADMIN": lambda pod: build(pod)["capabilities"]["add"].append("NET_ADMIN"),
            "privileged": lambda pod: build(pod).update(privileged=True),
            "keeping every capability": lambda pod: build(pod)["capabilities"].update(drop=[]),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                self.assertIn(reason, refused(mutate))

    def test_each_rule_refuses_for_its_own_reason(self) -> None:
        def lab(pod: dict) -> dict:
            return next(c for c in pod["spec"]["containers"] if c["name"] == "lab")
        cases = {
            "run on worker-4 only": lambda pod: pod["spec"].pop("nodeSelector"),
            "placed by the scheduler": lambda pod: pod["spec"].update(nodeName="worker-1"),
            "tolerate only the default": lambda pod: pod["spec"]["tolerations"].append({"key": "node-role.kubernetes.io/control-plane", "operator": "Exists"}),
            "run as seo-lab-k3s-ro": lambda pod: pod["spec"].update(automountServiceAccountToken=True),
            "use no host network": lambda pod: pod["spec"].update(hostNetwork=True),
            "are not privileged": lambda pod: lab(pod)["securityContext"].update(privileged=True),
            "run as non-root": lambda pod: pod["spec"]["securityContext"].update(runAsUser=0),
        }
        for phrase, mutate in cases.items():
            with self.subTest(phrase):
                pod = self.pod("sandbox-job.yaml")
                mutate(pod)
                self.assertEqual([message("moks-lab-jithendar-pods", phrase)], jithendar_lab_pod_refusals(pod))
        k3s = self.pod("k3s-ro-job.yaml")
        k3s["spec"]["serviceAccountName"] = "flow-runner"
        self.assertEqual([message("moks-lab-jithendar-pods", "run as seo-lab-k3s-ro")], jithendar_lab_pod_refusals(k3s))
        # Every validation of the policy is exercised above.
        phrases = set(cases)
        for v in POLICIES["moks-lab-jithendar-pods"]["spec"]["validations"]:
            self.assertTrue(any(p in v["message"] for p in phrases), v["message"])

    def test_other_pods_in_jithendar_are_not_its_business(self) -> None:
        pod = self.pod("sandbox-job.yaml")
        pod["metadata"]["labels"]["app"] = "flow-run"
        pod["spec"].pop("nodeSelector")
        self.assertEqual(([], []), admission(pod, None))

    def test_the_verify_script_checks_it_on_the_cluster(self) -> None:
        script = (ROOT / "scripts" / "lab-isolation-verify.sh").read_text(encoding="utf-8")
        self.assertIn("moks-lab-jithendar-pods; do", script)
        for phrase in ("run on worker-4 only", "are not privileged"):
            self.assertIn(phrase, script)
            message("moks-lab-jithendar-pods", phrase)


class Phase20(unittest.TestCase):
    """What seo-agent's Job templates (seo-agent-40-seo-agent.yaml) must change to start in moks-lab (KAN-193)."""

    @staticmethod
    def job(template: str) -> dict:
        data = one("ConfigMap", "seo-agent-lab-jobs", documents("seo-agent-40-seo-agent.yaml"))["data"]
        job = yaml.safe_load(data[template])
        job["metadata"]["namespace"] = NS
        job["metadata"]["name"] = "lab-run"
        return job

    @staticmethod
    def phase20(job: dict, role: str, gui: bool = False) -> dict:
        job = copy.deepcopy(job)
        tmpl = job["spec"]["template"]
        tmpl["metadata"]["labels"].update({"moks.io/lab-role": role, **({"moks.io/gui": "true"} if gui else {})})
        spec = tmpl["spec"]
        spec["serviceAccountName"] = "moks-lab-reader" if role == "reader" else "moks-lab-executor"
        spec["priorityClassName"] = "moks-lab-gui" if gui else "moks-lab-batch"
        spec["nodeSelector"] = dict(NODE_LABELS)
        spec.pop("tolerations", None)
        return job

    def test_todays_sandbox_template_is_refused_in_moks_lab(self) -> None:
        refused = lab_pod_refusals(self.job("sandbox-job.yaml"))
        for phrase in ("runs as moks-lab-executor", "select kubernetes.io/hostname=worker-4", "take PriorityClass"):
            self.assertTrue(any(phrase in r for r in refused), phrase)

    def test_the_sandbox_and_k3s_ro_templates_are_admitted_with_the_phase_20_changes(self) -> None:
        self.assertEqual([], lab_pod_refusals(self.phase20(self.job("sandbox-job.yaml"), "executor")))
        self.assertEqual([], lab_pod_refusals(self.phase20(self.job("sandbox-job.yaml"), "executor", gui=True)))
        self.assertEqual([], lab_pod_refusals(self.phase20(self.job("k3s-ro-job.yaml"), "reader")))

    def test_the_research_template_cannot_move_until_its_key_is_not_a_secret_reference(self) -> None:
        refused = lab_pod_refusals(self.phase20(self.job("research-job.yaml"), "executor"))
        self.assertEqual([message("moks-lab-pods", "read no Secret or ConfigMap into their environment")], refused)


if __name__ == "__main__":
    unittest.main()
