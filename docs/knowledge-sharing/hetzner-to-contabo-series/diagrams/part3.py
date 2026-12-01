#!/usr/bin/env python3
"""Figure for Part 3 of the Hetzner → Contabo series (content/blog/multi-arch-docker-images-github-actions-native-runners.mdx).

    python3 docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/part3.py   # writes contabo-series-multiarch.drawio
    bash docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/export.sh     # draw.io CLI → public/images/hetzner-to-contabo-series/

The jobs, runners, concurrency groups, commands and timings are those of moks-cms .github/workflows/ci-moks-cms.yml at
ac24805 and its run 46428428724 (the #242 release); see ../evidence/part3.txt. Running this script overwrites hand edits
to the .drawio file.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, Diagram  # noqa: E402

HERE = Path(__file__).resolve().parent

ARROWS["job"] = ("#0f766e", 1.5, "8 4", "Job order (needs)")
ARROWS["image"] = ("#b45309", 2, None, "Image pushed or joined")
ARROWS["pull"] = ("#475569", 1.5, None, "A node pulls its own CPU's build")


def multiarch():
    d = Diagram("contabo-series-multiarch", 1000, 820, "One tag, two CPUs: how a moks-cms release is built since 30 November")

    d.node("merge", "ops", 360, 48, 280, 44, "Pull request merged", "the only thing that starts a release")

    d.zone("matrix", "release: a matrix, one job per CPU", 20, 118, 960, 172, tone="cluster")
    d.node("arm", "compute", 40, 150, 440, 120, "release (arm64)",
           "runs-on: ubuntu-24.04-arm (native, no QEMU)",
           "concurrency: moks-cms-release-arm64",
           "docker build --platform linux/arm64 --provenance=false",
           "smoke tests, then push only pr-N-arm64",
           "30 Nov (run 46428428724): 5m26s", align="left")
    d.node("amd", "compute", 520, 150, 440, 120, "release (amd64)",
           "runs-on: ubuntu-24.04 (native, no QEMU)",
           "concurrency: moks-cms-release-amd64",
           "docker build --platform linux/amd64 --provenance=false",
           "smoke tests, then push only pr-N-amd64",
           "30 Nov (run 46428428724): 5m07s", align="left")

    d.node("reg", "data", 300, 318, 400, 76, "ghcr.io/mrjithendar/moks-cms",
           "pr-N-arm64 and pr-N-amd64: one CPU each",
           "no tag a site pulls has moved yet", shape="db")

    d.node("publish", "ops", 40, 430, 440, 106, "publish (needs both release jobs)",
           "docker buildx imagetools create -t pr-N \\",
           "    pr-N-arm64 pr-N-amd64",
           "then -t latest pr-N: in the registry, no rebuild",
           "30 Nov: 24s", align="left")
    d.node("check", "ops", 520, 430, 440, 106, "Check every tag",
           "imagetools inspect: the platforms it holds",
           "must be exactly: linux/amd64 linux/arm64",
           "anything else: ::error:: and the job fails",
           "(unknown/unknown attestation entries skipped)", align="left")

    d.node("index", "data", 300, 566, 400, 92, "pr-N and latest: one image index",
           "linux/arm64 → the arm64 build's digest",
           "linux/amd64 → the amd64 build's digest", shape="db")

    d.node("mk4", "compute", 40, 690, 380, 60, "mk4 (Hetzner): arm64 nodes", "pull the linux/arm64 entry")
    d.node("cb", "compute", 580, 690, 380, 60, "contabo-k3s: amd64 nodes", "pull the linux/amd64 entry")

    d.edge("merge", "arm", kind="job", exit=(0.25, 1), entry=(0.5, 0))
    d.edge("merge", "amd", kind="job", exit=(0.75, 1), entry=(0.5, 0))
    d.edge("arm", "reg", "push pr-N-arm64", kind="image", exit=(0.5, 1), entry=(0.2, 0))
    d.edge("amd", "reg", "push pr-N-amd64", kind="image", exit=(0.5, 1), entry=(0.8, 0))
    d.edge("reg", "publish", "both passed", kind="job", exit=(0.3, 1), entry=(380 / 440, 0))
    d.edge("publish", "check", "then", kind="job", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("publish", "index", "creates", kind="image", exit=(380 / 440, 1), entry=(0.3, 0))
    d.edge("check", "index", "inspects", kind="job", exit=(60 / 440, 1), entry=(0.7, 0))
    d.edge("index", "mk4", "linux/arm64", kind="pull", exit=(0, 0.5), entry=(0.5, 0))
    d.edge("index", "cb", "linux/amd64", kind="pull", exit=(1, 0.5), entry=(0.5, 0))

    d.text("rag", 20, 768, 960, 36,
           "moks-rag and practice-programming build the same way. moks-rag uses docker/build-push-action with one GitHub "
           "Actions cache per architecture (scope=rag-api-arm64 and scope=rag-api-amd64), so the two builds never "
           "overwrite each other's cache.", size=11)
    d.legend(816, labels={"ops": "Workflow steps", "compute": "Runners and cluster nodes", "data": "ghcr.io"})
    return d


def main():
    for d in (multiarch(),):
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print(f"{d.name}.drawio: {d.w} x {d.h}")


if __name__ == "__main__":
    main()
