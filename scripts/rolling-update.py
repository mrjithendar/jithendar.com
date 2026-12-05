#!/usr/bin/env python3
"""A deploy is a rolling update of what changed, never a restart (deploy-kubernetes.yml).

  scripts/rolling-update.py prepare --image ghcr.io/mrjithendar/moks-cms --image ghcr.io/mrjithendar/moks-cms-runner \
      rendered.yaml [more.yaml ...]
  scripts/rolling-update.py apply --namespace jithendar [--timeout 5m] [--summary FILE] rendered.yaml
                                                                                            (KUBECONFIG set)

prepare rewrites the rendered files in place, before the deploy diffs and applies them:
- Every container of a Deployment, StatefulSet or DaemonSet that runs a repository named by --image gets that tag's
  digest now (ghcr.io/x/y:latest → ghcr.io/x/y@sha256:...), read from ghcr.io the same way moks-cms's release reads
  it before its own rolling update (moks-cms scripts/rollout-update.py). So a deploy changes a pod template's image
  only when :latest has moved since the release rolled it, and never undoes the release's pin by writing :latest back
  (2026-12-05: the deploy re-applied :latest and restarted all five workloads two minutes after a release had rolled
  three of them). Other images are left as written: practice-catalog:latest (init container) is restarted by
  practice-programming itself, practice-executor names a commit.
- Every such workload's pod template gets annotation jithendar.com/config-hash: a hash of the ConfigMaps in these
  files that its pods read (envFrom, env, volumes). A ConfigMap without a content hash in its name (seo-agent-config)
  then rolls exactly the workloads that read it when it changes, and nothing else.

apply applies one rendered file, then waits (kubectl rollout status) for each Deployment, StatefulSet and DaemonSet in
it whose pod template the apply changed. The others are not touched: nothing is restarted. A workload this file does
not name (the practice executor) is never touched. Exit 1 when the apply fails or a rollout is not ready within
--timeout (its pods are printed).

Prints GitHub Actions annotations. Needs PyYAML. KUBECTL overrides the kubectl binary.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import yaml

KINDS = {"Deployment": "deployment", "StatefulSet": "statefulset", "DaemonSet": "daemonset"}
ANNOTATION = "jithendar.com/config-hash"
REGISTRY = "ghcr.io/"
MANIFESTS = ", ".join(("application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
                       "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"))

Run = Callable[[list[str]], subprocess.CompletedProcess]
Say = Callable[[str], None]
Resolve = Callable[[str], str]


def say_now(text: str) -> None:
    print(text, flush=True)  # CI's stdout is a pipe: unflushed lines all show up at the end of the step


def kubectl(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([os.environ.get("KUBECTL", "kubectl"), *args], capture_output=True, text=True, check=False)


def split(image: str) -> tuple[str, str]:
    """(repository, tag) of an image; the tag is "" for a digest reference, "latest" when none is named."""
    if "@" in image:
        return image.split("@", 1)[0], ""
    name, slash = image, image.rfind("/")
    colon = name.rfind(":")
    if colon > slash:
        return name[:colon], name[colon + 1:]
    return name, "latest"


def digest(image: str) -> str:
    """The digest a ghcr.io tag points to now (the multi-arch index when there is one)."""
    repo, tag = split(image)
    if not repo.startswith(REGISTRY):
        raise ValueError(f"{image}: only ghcr.io images can be pinned")
    path = repo.removeprefix(REGISTRY)
    with urllib.request.urlopen(f"https://ghcr.io/token?scope=repository:{path}:pull", timeout=20) as r:
        token = json.load(r)["token"]
    request = urllib.request.Request(f"https://ghcr.io/v2/{path}/manifests/{tag}", method="HEAD",
                                     headers={"Authorization": f"Bearer {token}", "Accept": MANIFESTS})
    with urllib.request.urlopen(request, timeout=20) as r:
        found = r.headers.get("Docker-Content-Digest", "")
    if not found.startswith("sha256:"):
        raise ValueError(f"{image}: ghcr.io answered without a digest")
    return found


def pod_spec(doc: dict) -> dict:
    return ((doc.get("spec") or {}).get("template") or {}).get("spec") or {}


def ref(doc: dict) -> str:
    return f"{KINDS[doc['kind']]}/{doc['metadata']['name']}"


def config_maps_read(pod: dict) -> set[str]:
    names: set[str] = set()
    for c in (pod.get("initContainers") or []) + (pod.get("containers") or []):
        for source in c.get("envFrom") or []:
            if (source.get("configMapRef") or {}).get("name"):
                names.add(source["configMapRef"]["name"])
        for env in c.get("env") or []:
            key = ((env.get("valueFrom") or {}).get("configMapKeyRef") or {})
            if key.get("name"):
                names.add(key["name"])
    for volume in pod.get("volumes") or []:
        if (volume.get("configMap") or {}).get("name"):
            names.add(volume["configMap"]["name"])
        for source in (volume.get("projected") or {}).get("sources") or []:
            if (source.get("configMap") or {}).get("name"):
                names.add(source["configMap"]["name"])
    return names


def prepare(files: list[Path], pinned: list[str], resolve: Resolve = digest, say: Say = say_now) -> int:
    documents = {path: [d for d in yaml.safe_load_all(path.read_text(encoding="utf-8")) if d is not None] for path in files}
    every = [d for docs in documents.values() for d in docs if isinstance(d, dict)]
    config_maps = {d["metadata"]["name"]: d for d in every if d.get("kind") == "ConfigMap" and (d.get("metadata") or {}).get("name")}
    wanted = {split(image)[0] for image in pinned}
    resolved: dict[str, str] = {}
    problems = 0

    for d in every:
        if d.get("kind") not in KINDS:
            continue
        pod = pod_spec(d)
        for c in (pod.get("initContainers") or []) + (pod.get("containers") or []):
            image = c.get("image", "")
            repo, tag = split(image)
            if repo not in wanted or not tag:
                continue  # not ours, or already a digest
            if image not in resolved:
                try:
                    resolved[image] = f"{repo}@{resolve(image)}"
                except (urllib.error.URLError, KeyError, ValueError, OSError) as e:
                    say(f"::error::Could not read the digest of {image} from ghcr.io, so nothing was applied: {e}")
                    resolved[image] = ""
                    problems += 1
            if not resolved[image]:
                continue
            c["image"] = resolved[image]
            say(f"{ref(d)} {c.get('name', '?')}: {image} → {resolved[image]}")

        read = sorted(n for n in config_maps_read(pod) if n in config_maps)
        if read:
            content = [[n, config_maps[n].get("data") or {}, config_maps[n].get("binaryData") or {}] for n in read]
            value = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()[:16]
            template = d["spec"]["template"]
            template.setdefault("metadata", {}).setdefault("annotations", {})[ANNOTATION] = value
            say(f"{ref(d)}: {ANNOTATION} {value} ({', '.join(read)})")

    if problems:
        return 1
    for path, docs in documents.items():
        path.write_text(yaml.safe_dump_all(docs, sort_keys=False), encoding="utf-8")
    return 0


@dataclass
class Result:
    name: str
    rolled: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error and not self.failed

    def markdown(self) -> str:
        lines = [f"### Rolling update: {self.name}", ""]
        if self.error:
            lines.append(f"- **Not applied:** {self.error}")
        if self.rolled:
            lines.append(f"- New pod template, rolled out and ready: {' '.join(self.rolled)}")
        if self.failed:
            lines.append(f"- **Not ready:** {' '.join(self.failed)}")
        if self.unchanged:
            lines.append(f"- Unchanged, not restarted: {' '.join(self.unchanged)}")
        if not (self.error or self.rolled or self.failed or self.unchanged):
            lines.append("- No Deployment, StatefulSet or DaemonSet in this group.")
        return "\n".join(lines) + "\n"


def template_of(namespace: str, workload: str, run: Run) -> tuple[str | None, dict]:
    """The live pod template as canonical JSON (None when the workload does not exist yet), and the object."""
    r = run(["-n", namespace, "get", workload, "-o", "json", "--ignore-not-found"])
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or f"kubectl exited {r.returncode}")
    if not r.stdout.strip():
        return None, {}
    obj = json.loads(r.stdout)
    return json.dumps((obj.get("spec") or {}).get("template"), sort_keys=True), obj


def apply(path: Path, namespace: str, timeout: str, run: Run = kubectl, say: Say = say_now) -> Result:
    result = Result(path.stem)
    docs = [d for d in yaml.safe_load_all(path.read_text(encoding="utf-8")) if isinstance(d, dict)]
    workloads = sorted({ref(d) for d in docs if d.get("kind") in KINDS})

    def echo(*texts: str | None) -> None:
        text = next((t.strip() for t in texts if t and t.strip()), "")
        if text:
            say(text)

    try:
        before = {w: template_of(namespace, w, run)[0] for w in workloads}
    except RuntimeError as e:
        result.error = f"could not read the workloads before applying: {e}"
        say(f"::error::{path.name}: {result.error}")
        return result

    r = run(["apply", "-f", str(path)])
    echo(r.stdout)
    if r.returncode != 0:
        result.error = (r.stderr or r.stdout).strip() or f"kubectl apply exited {r.returncode}"
        say(f"::error::kubectl apply -f {path.name} failed: {result.error}")
        return result

    changed = []
    for w in workloads:
        try:
            after, obj = template_of(namespace, w, run)
        except RuntimeError as e:
            say(f"::error::{w}: could not read it after applying: {e}")
            result.failed.append(w)
            continue
        if after is not None and after == before[w]:
            result.unchanged.append(w)
        else:
            changed.append((w, obj))
    if result.unchanged:
        say(f"Unchanged, not restarted: {' '.join(result.unchanged)}")

    # The rollouts run side by side; each wait ends when that one is done.
    for w, obj in changed:
        if (obj.get("spec") or {}).get("paused"):
            say(f"::warning::{w} is paused: its new pod template waits until someone runs kubectl rollout resume {w}")
            result.failed.append(w)
            continue
        say(f"{w}: new pod template, rolling update")
        s = run(["-n", namespace, "rollout", "status", w, f"--timeout={timeout}"])
        echo(s.stdout)
        if s.returncode == 0:
            result.rolled.append(w)
            continue
        say(f"::error::{w} was not ready within {timeout}: {(s.stderr or s.stdout).strip()}")
        result.failed.append(w)
        labels = ((obj.get("spec") or {}).get("selector") or {}).get("matchLabels") or {}
        if labels:
            pods = run(["-n", namespace, "get", "pods", "-l", ",".join(f"{k}={v}" for k, v in sorted(labels.items())), "-o", "wide"])
            echo(pods.stdout, pods.stderr)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", help="pin --image tags to their digests and hash each workload's ConfigMaps, in place")
    p.add_argument("--image", action="append", default=[], metavar="REPOSITORY", help="repeatable; a tag is ignored")
    p.add_argument("files", nargs="+", type=Path)
    a = sub.add_parser("apply", help="apply one rendered file and wait for the workloads whose pod template changed")
    a.add_argument("--namespace", required=True)
    a.add_argument("--timeout", default="5m", help="how long each rollout may take (kubectl rollout status)")
    a.add_argument("--summary", help="append a Markdown summary to this file ($GITHUB_STEP_SUMMARY)")
    a.add_argument("file", type=Path)
    args = parser.parse_args(argv)

    if args.command == "prepare":
        return prepare(args.files, args.image)
    result = apply(args.file, args.namespace, args.timeout, run=kubectl)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as f:
            f.write(result.markdown())
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
