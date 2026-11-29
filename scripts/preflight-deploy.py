#!/usr/bin/env python3
"""Refuse a deploy before anything changes when it names something that is not there (deploy-kubernetes.yml).

  scripts/preflight-deploy.py images <rendered.yaml>...     every ghcr.io image can be pulled without a login
  scripts/preflight-deploy.py accounts <rendered.yaml>...   every serviceAccountName exists in namespace jithendar
                                                            (needs kubectl and a kubeconfig)

On 2026-11-29 manifests that named images not yet published were applied and the rollout stuck. Images are also read
from manifests inside ConfigMaps (the flow run pod's template); a tag with {build} is filled in by the agent when it
runs, so its repository's :latest stands for it. Exit 1 with one ::error:: line per missing thing. Needs PyYAML.
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request

import yaml

NAMESPACE = "jithendar"
REGISTRY = "ghcr.io/"
MANIFESTS = ", ".join(("application/vnd.oci.image.index.v1+json", "application/vnd.oci.image.manifest.v1+json",
                       "application/vnd.docker.distribution.manifest.list.v2+json", "application/vnd.docker.distribution.manifest.v2+json"))


def walk(node):
    """Every mapping in a manifest, including those of YAML documents kept as text in a ConfigMap."""
    if isinstance(node, dict):
        yield node
        if node.get("kind") == "ConfigMap":
            for value in (node.get("data") or {}).values():
                try:
                    inner = yaml.safe_load(value)
                except yaml.YAMLError:
                    continue
                if isinstance(inner, dict):
                    yield from walk(inner)
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def named(documents: list, key: str) -> list[str]:
    return sorted({str(m[key]) for d in documents if d for m in walk(d) if isinstance(m.get(key), str)})


def reference(image: str) -> tuple[str, str]:
    """(repository path, tag or digest) of a ghcr.io image."""
    path = image.removeprefix(REGISTRY)
    if "@" in path:
        repo, digest = path.split("@", 1)
        return repo.split(":", 1)[0], digest
    repo, _, tag = path.partition(":")
    return repo, "latest" if not tag or "{build}" in tag else tag


def pullable(image: str) -> bool:
    repo, tag = reference(image)
    try:
        with urllib.request.urlopen(f"https://ghcr.io/token?scope=repository:{repo}:pull", timeout=20) as r:
            token = json.load(r)["token"]
        request = urllib.request.Request(f"https://ghcr.io/v2/{repo}/manifests/{tag}", method="HEAD", headers={"Authorization": f"Bearer {token}", "Accept": MANIFESTS})
        with urllib.request.urlopen(request, timeout=20):
            return True
    except (urllib.error.URLError, KeyError, ValueError):
        return False


def account_exists(name: str) -> bool:
    out = subprocess.run(["kubectl", "-n", NAMESPACE, "get", "serviceaccount", name, "--ignore-not-found", "-o", "name"], check=True, capture_output=True, text=True)
    return bool(out.stdout.strip())


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("images", "accounts"):
        print(__doc__, file=sys.stderr)
        return 2
    documents: list = []
    for path in argv[2:]:
        with open(path, encoding="utf-8") as f:
            documents.extend(yaml.safe_load_all(f))
    problems: list[str] = []
    if argv[1] == "images":
        for image in named(documents, "image"):
            if image.startswith(REGISTRY) and not pullable(image):
                repo, tag = reference(image)
                problems.append(f"{REGISTRY}{repo}:{tag} cannot be pulled without a login: publish it (and make the package public) before deploying a manifest that names it")
    else:
        # The workloads' accounts, and the one in the flow run pod's template (a ConfigMap): without it no run gets a pod.
        own = [d for d in documents if d and d.get("kind") in ("Deployment", "StatefulSet", "ConfigMap")]
        for name in named(own, "serviceAccountName"):
            if not account_exists(name):
                problems.append(f"ServiceAccount {NAMESPACE}/{name} does not exist: a person creates it first (kubernetes/README.md)")
    for p in dict.fromkeys(problems):
        print(f"::error::{p}", file=sys.stderr)
    if not problems:
        print(f"preflight {argv[1]}: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
