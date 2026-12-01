#!/usr/bin/env python3
"""The Deployments and StatefulSets in rendered manifests that run a given image, as kind/name lines for `kubectl`.

  python3 scripts/rollouts-by-image.py ghcr.io/mrjithendar/moks-cms-runner site.yaml seo-agent.yaml

The deploy (.github/workflows/deploy-kubernetes.yml) restarts only the website or only the crews when a manual run
asks for it: the website is every workload whose containers run ghcr.io/mrjithendar/moks-cms, the crews every one
that runs ghcr.io/mrjithendar/moks-cms-runner. Picking by image rather than by name covers a new Deployment without
an edit here. The repository must match exactly (tag and digest ignored): `moks-cms` is a prefix of
`moks-cms-runner`. Init containers do not count (the site's practice-catalog init container is not the site).
Needs PyYAML.
"""
from __future__ import annotations

import sys

import yaml

KINDS = {"Deployment": "deployment", "StatefulSet": "statefulset"}


def repository(image: str) -> str:
    """ghcr.io/a/b:tag@sha256:… → ghcr.io/a/b (a registry port, host:5000/x, is not a tag)."""
    name = image.split("@", 1)[0]
    slash = name.rfind("/")
    colon = name.rfind(":")
    return name[:colon] if colon > slash else name


def workloads(docs: list, image: str) -> list[str]:
    out = []
    for d in docs:
        if not isinstance(d, dict) or d.get("kind") not in KINDS:
            continue
        containers = ((((d.get("spec") or {}).get("template") or {}).get("spec") or {}).get("containers")) or []
        if any(repository(str(c.get("image") or "")) == image for c in containers):
            ref = f"{KINDS[d['kind']]}/{d['metadata']['name']}"
            if ref not in out:
                out.append(ref)
    return out


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    image, files = sys.argv[1], sys.argv[2:]
    docs = [d for f in files for d in yaml.safe_load_all(open(f, encoding="utf-8"))]
    for ref in workloads(docs, image):
        print(ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
