#!/usr/bin/env python3
"""The Deployments in rendered manifests whose pods run an older image than the registry has under their tag now.

  python3 scripts/rollouts-behind.py [--namespace jithendar] site.yaml seo-agent.yaml     (KUBECONFIG set)

A manual deploy restarts what its `restart` input names, and a person picks that from the summary of the last moks-cms
release, which lists only that release's images. A release of the other image before it then never reaches its pods:
from 2026-12-03 11:25 to 2026-12-04 08:10 every deploy said `website`, so the SEO agent and the flow run pods (they run
the agent's own build) stayed on 12-03's build, and lab verification kept failing after its fix was released.

The deploy (.github/workflows/deploy-kubernetes.yml) restarts every workload this lists as well, whatever `restart` says.
A workload is behind when one of its pods runs, in a container, an image digest other than the one the container's
image tag has in the registry now. Only containers that a restart actually moves count: a ghcr.io image named by tag
and pulled Always (explicitly, or by default for :latest). Init containers do not count (rollouts-by-image.py).

Prints kind/name lines on stdout, and why on stderr. Whatever it cannot read (the registry, the pods, a selector it
does not understand) leaves that workload out with a warning on stderr; it exits 0 so that it never fails a deploy.
Needs PyYAML and kubectl.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Callable, Iterable

import yaml

KINDS = {"Deployment": "deployment", "StatefulSet": "statefulset"}
REGISTRY = "ghcr.io/"
MANIFESTS = ", ".join(("application/vnd.oci.image.index.v1+json", "application/vnd.oci.image.manifest.v1+json",
                       "application/vnd.docker.distribution.manifest.list.v2+json", "application/vnd.docker.distribution.manifest.v2+json"))

Lookup = Callable[[str], "str | None"]  # image reference → its digest in the registry now
Pods = Callable[[str, dict], "list[dict] | None"]  # namespace, matchLabels → pod objects


def tag_of(image: str) -> str | None:
    """The tag of an image named by tag ("latest" when it names none), or None when it is pinned by digest."""
    if "@" in image:
        return None
    name = image.rsplit("/", 1)[-1]
    return name.split(":", 1)[1] if ":" in name else "latest"


def pulled_always(container: dict) -> bool:
    """Kubernetes' default: Always for :latest or no tag, IfNotPresent for any other tag."""
    policy = container.get("imagePullPolicy")
    if policy:
        return policy == "Always"
    return tag_of(str(container.get("image") or "")) == "latest"


def digest_of(image_id: str) -> str:
    """containerd 'ghcr.io/a/b@sha256:…', Docker 'docker-pullable://…@sha256:…', or a bare 'sha256:…' → 'sha256:…'."""
    return image_id.rsplit("@", 1)[-1]


def registry_digest(image: str) -> str | None:
    """The digest the registry has for a ghcr.io image tag now (the index digest for a multi-architecture tag, which is
    what a pod's imageID records), read without a login. None when it cannot be read."""
    path = image.removeprefix(REGISTRY)
    repo, _, tag = path.partition(":")
    try:
        with urllib.request.urlopen(f"https://ghcr.io/token?scope=repository:{repo}:pull", timeout=20) as r:
            token = json.load(r)["token"]
        request = urllib.request.Request(f"https://ghcr.io/v2/{repo}/manifests/{tag or 'latest'}", method="HEAD",
                                         headers={"Authorization": f"Bearer {token}", "Accept": MANIFESTS})
        with urllib.request.urlopen(request, timeout=20) as r:
            return r.headers.get("Docker-Content-Digest") or None
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
        return None


def kubectl_pods(namespace: str, labels: dict) -> list[dict] | None:
    selector = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
    out = subprocess.run(["kubectl", "-n", namespace, "get", "pods", "-l", selector, "-o", "json"], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    try:
        return json.loads(out.stdout).get("items") or []
    except ValueError:
        return None


def behind(docs: Iterable, namespace: str, lookup: Lookup = registry_digest, pods: Pods = kubectl_pods,
           warn: Callable[[str], None] = lambda m: print(m, file=sys.stderr)) -> list[str]:
    out: list[str] = []
    known: dict[str, str | None] = {}
    for d in docs:
        if not isinstance(d, dict) or d.get("kind") not in KINDS:
            continue
        ref = f"{KINDS[d['kind']]}/{d['metadata']['name']}"
        spec = d.get("spec") or {}
        containers = [c for c in (((spec.get("template") or {}).get("spec") or {}).get("containers") or [])
                      if str(c.get("image") or "").startswith(REGISTRY) and tag_of(str(c.get("image"))) and pulled_always(c)]
        if not containers or ref in out:
            continue
        selector = spec.get("selector") or {}
        labels = selector.get("matchLabels") or {}
        if not labels or selector.get("matchExpressions"):
            warn(f"::warning::{ref}: not checked against the registry (its selector is not plain matchLabels)")
            continue
        running = pods(d["metadata"].get("namespace") or namespace, labels)
        if running is None:
            warn(f"::warning::{ref}: not checked against the registry (its pods could not be read)")
            continue
        reasons = []
        for c in containers:
            image = str(c["image"])
            if image not in known:
                known[image] = lookup(image)
            want = known[image]
            if not want:
                warn(f"::warning::{ref}: {image} could not be read from the registry, so its pods were not compared")
                continue
            for pod in running:
                if (pod.get("metadata") or {}).get("deletionTimestamp"):
                    continue
                for status in (pod.get("status") or {}).get("containerStatuses") or []:
                    have = digest_of(str(status.get("imageID") or ""))
                    if status.get("name") == c.get("name") and have.startswith("sha256:") and have != want:
                        reasons.append(f"pod {pod['metadata']['name']} runs {have[:19]}…, {image} is {want[:19]}… now")
        if reasons:
            warn(f"{ref} is behind the registry: " + "; ".join(sorted(set(reasons))))
            out.append(ref)
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--namespace", default="jithendar")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    docs = [d for f in args.files for d in yaml.safe_load_all(open(f, encoding="utf-8"))]
    for ref in behind(docs, args.namespace):
        print(ref)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
