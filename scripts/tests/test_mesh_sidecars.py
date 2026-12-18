"""Every meshed pod that a NetworkPolicy isolates for egress can still reach istiod, or its sidecar never gets ready.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)

Namespace jithendar injects an Istio sidecar into every pod (istio-injection=enabled) and mTLS is STRICT. A pod whose
egress a NetworkPolicy restricts needs istio-system:15012, from its own policy or from NetworkPolicy istio-sidecars
(75-mesh.yaml); otherwise the proxy never becomes ready and the application never starts. That was the (now retired)
Lab pods until 2026-12-04: every Lab Job timed out after 45 s with only istio-proxy started.
"""
from __future__ import annotations

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
KUBERNETES = ROOT / "kubernetes"


def documents() -> list[dict]:
    out = []
    for path in sorted(KUBERNETES.glob("*.yaml")):
        out += [d for d in yaml.safe_load_all(path.read_text(encoding="utf-8")) if isinstance(d, dict)]
    return out


def apps(selector: dict) -> set[str]:
    """The app label values a podSelector names (matchLabels app, or matchExpressions app In [...])."""
    out = set()
    if "app" in (selector.get("matchLabels") or {}):
        out.add(selector["matchLabels"]["app"])
    for e in selector.get("matchExpressions") or []:
        if e.get("key") == "app" and e.get("operator") == "In":
            out.update(e.get("values") or [])
    return out


def reaches_istiod(policy: dict) -> bool:
    for rule in policy["spec"].get("egress") or []:
        to_istio = any(((t.get("namespaceSelector") or {}).get("matchLabels") or {}).get("kubernetes.io/metadata.name") == "istio-system" for t in rule.get("to") or [])
        if to_istio and any(p.get("port") == 15012 for p in rule.get("ports") or []):
            return True
    return False


def injected(template: dict) -> bool:
    labels = (template.get("metadata") or {}).get("labels") or {}
    annotations = (template.get("metadata") or {}).get("annotations") or {}
    return str(labels.get("sidecar.istio.io/inject", annotations.get("sidecar.istio.io/inject", "true"))).lower() != "false"


def pod_templates(docs: list[dict]) -> dict[str, dict]:
    """app label → pod template, for workloads and for any Job template kept as text in a ConfigMap."""
    out: dict[str, dict] = {}

    def add(obj: dict) -> None:
        template = ((obj.get("spec") or {}).get("template")) or {}
        app = ((template.get("metadata") or {}).get("labels") or {}).get("app")
        if app:
            out[app] = template

    for d in docs:
        if d.get("kind") in ("Deployment", "StatefulSet", "Job"):
            add(d)
        elif d.get("kind") == "ConfigMap":
            for text in (d.get("data") or {}).values():
                if "kind: Job" in text:
                    try:
                        job = yaml.safe_load(text)
                    except yaml.YAMLError:
                        continue
                    if isinstance(job, dict):
                        add(job)
    return out


class Sidecars(unittest.TestCase):
    def test_every_isolated_meshed_pod_reaches_istiod(self) -> None:
        docs = [d for d in documents() if (d.get("metadata") or {}).get("namespace") == "jithendar"]
        policies = [d for d in docs if d["kind"] == "NetworkPolicy"]
        covered = set().union(*(apps(p["spec"]["podSelector"]) for p in policies if reaches_istiod(p)))
        templates = pod_templates(documents())
        missing = []
        for p in policies:
            if "Egress" not in (p["spec"].get("policyTypes") or []):
                continue
            for app in apps(p["spec"]["podSelector"]):
                template = templates.get(app)
                if template is not None and injected(template) and app not in covered:
                    missing.append(f"{app} (NetworkPolicy {p['metadata']['name']})")
        self.assertEqual([], sorted(set(missing)), "add these apps to NetworkPolicy istio-sidecars in 75-mesh.yaml")

    def test_the_retired_lab_pods_stay_out(self) -> None:
        # The Lab pods are retired (moks-cms D-444, 2026-12-18): no Job template, NetworkPolicy or mesh entry for them.
        names = {(d.get("kind"), (d.get("metadata") or {}).get("name") or "") for d in documents()}
        self.assertFalse({n for n in names if n[1].startswith("seo-lab") or n[1] == "seo-agent-lab-jobs"})
        self.assertFalse({a for a in pod_templates(documents()) if a.startswith("seo-lab")})
        sidecars = next(d for d in documents() if d["kind"] == "NetworkPolicy" and d["metadata"]["name"] == "istio-sidecars")
        self.assertFalse({a for a in apps(sidecars["spec"]["podSelector"]) if a.startswith("seo-lab")})


if __name__ == "__main__":
    unittest.main()
