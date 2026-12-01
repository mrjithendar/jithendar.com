#!/usr/bin/env python3
"""Figures for Part 1, content/blog/hetzner-to-contabo-k3s-migration-plan.mdx.

    python3 docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/part1.py   # writes the .drawio files
    bash docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/export.sh     # draw.io CLI -> public/images/...

Sources: k8s-deployments hetzner-k3s.yaml, contabo-k3s/terraform/nodes.auto.tfvars, cluster-migration/README.md
(see ../evidence/part1.txt). Running this script overwrites hand edits to the .drawio files.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, Diagram  # noqa: E402

ARROWS["next"] = ("#475569", 1.5, None, "Next phase")
ARROWS["rollback"] = ("#b91c1c", 1.5, "3 3", "Rollback path")
ARROWS["copy"] = ("#b45309", 2, "2 3", "Copied by Migrate cluster")

HERE = Path(__file__).resolve().parent


def architecture():
    d = Diagram("contabo-series-architecture", 1000, 700,
                "jithendar.com's k3s cluster before and after the move, and how each part gets across")
    d.node("visitors", "client", 400, 44, 200, 42, "Visitors")
    d.node("cf", "network", 330, 108, 340, 58, "Cloudflare", "proxy (CDN), SSL Full (strict), DNS")

    # Before
    d.zone("hz", "Before: mk4, Hetzner, arm64", 20, 196, 470, 360, tone="cluster")
    d.node("lb", "network", 140, 292, 250, 58, "mk4-edge (Hetzner LB11)", "PROXY protocol to the gateway")
    d.node("gw", "network", 140, 364, 250, 58, "Istio ingress gateway", "Service type LoadBalancer")
    d.node("hm", "compute", 36, 436, 210, 58, "master1: CAX11", "2 vCPU, 4 GB, arm64")
    d.node("hw", "compute", 262, 436, 212, 58, "worker1-3: 3 x CAX21", "4 vCPU, 8 GB each, arm64")
    d.text("hz-net", 36, 502, 440, 50, "Hetzner private network, flannel without encryption.<br>"
           "Built from a laptop: hetzner-k3s create --config hetzner-k3s.yaml<br>"
           "One control plane, no load balancer for the API.")

    # After
    d.zone("ct", "After: contabo-k3s, amd64", 510, 196, 470, 360, tone="cluster")
    d.node("dns", "network", 620, 220, 250, 58, "3 proxied A records", "one per worker, round-robin")
    d.node("hap", "network", 620, 292, 250, 58, "HAProxy on every worker", ":80, :443 -> send-proxy-v2")
    d.node("gw2", "network", 620, 364, 250, 58, "Istio ingress gateway", "NodePort 31080 / 31443")
    d.node("cm", "compute", 526, 436, 210, 58, "master-1: Cloud VPS 4", "4 vCPU, 8 GB, amd64")
    d.node("cw", "compute", 752, 436, 212, 58, "worker-1..3: Cloud VPS 6", "NVMe, 6 vCPU, 12 GB each")
    d.text("ct-net", 526, 502, 440, 50, "Contabo private network, flannel VXLAN over it.<br>"
           "Built by GitHub Actions: Terraform, then Ansible.")

    d.edge("visitors", "cf", kind="sync")
    d.edge("cf", "lb", "mk4's record", kind="sync", exit=(0.2, 1), entry=(0.5, 0), via=[(398, 182), (265, 182)])
    d.edge("cf", "dns", "3 worker records", kind="sync", exit=(0.8, 1), entry=(0.5, 0), via=[(602, 182), (745, 182)])
    d.edge("lb", "gw", kind="sync")
    d.edge("gw", "hw", kind="sync", exit=(0.85, 1), entry=((352.5 - 262) / 212, 0))
    d.edge("dns", "hap", kind="sync")
    d.edge("hap", "gw2", "PROXY v2", kind="sync")
    d.edge("gw2", "cw", kind="sync", exit=(0.85, 1), entry=((832.5 - 752) / 212, 0))

    # How each part reaches the new cluster
    d.text("how", 250, 572, 730, 18, "<b>How each part reaches contabo-k3s</b>", color="#0f172a")
    d.node("mig", "data", 20, 598, 280, 62, "Migrate cluster workflow", "Secrets, namespace labels,", "databases, volume contents")
    d.node("create", "ops", 560, 598, 205, 62, "Create Contabo k3s", "servers, k3s and the", "platform stack")
    d.node("apps", "ops", 775, 598, 205, 62, "App pipelines (Git)", "jithendar.com, practice,", "moks-rag, dashboards")
    d.edge("hz", "mig", "what Git doesn't have", kind="copy", exit=(140 / 470, 1), entry=(0.5, 0))
    d.edge("mig", "ct", kind="copy", exit=(1, 0.5), entry=(28 / 470, 1), via=[(538, 629)])
    d.edge("create", "ct", kind="control", exit=(0.5, 0), entry=(152.5 / 470, 1))
    d.edge("apps", "ct", kind="control", exit=(0.5, 0), entry=(367.5 / 470, 1))
    d.legend(676, labels={"client": "Visitors", "network": "Edge and routing", "compute": "Servers",
                          "data": "Copied by a workflow", "ops": "Built from Git"})
    return d


DO_KIND = {"ops": "ops", "dns": "network", "copy": "data", "hetzner": "external"}
PHASES = [
    ("Phase 0: prepare", ["mk4 serves alone"], [
        ("ops", "Servers and k3s", "GitHub Actions: Terraform,", "then Ansible and k3s-ansible"),
        ("ops", "Images for both CPUs", "arm64 for mk4, amd64 for", "Contabo, one tag for both"),
        ("ops", "Platform and pipelines", "Create Contabo k3s; apps reach", "the API through an SSH tunnel"),
    ]),
    ("Phase 1: build", ["both clusters in rotation"], [
        ("dns", "Contabo in the rotation", "3 worker records at Cloudflare,", "beside mk4's record"),
        ("copy", "secrets step", "hand-made Secrets and", "namespace labels copied"),
        ("ops", "Applications on Contabo", "deployed from Git while", "mk4 still serves"),
    ]),
    ("Phase 2: trial run", ["mk4 keeps serving"], [
        ("copy", "databases step", "a copy while mk4 serves;", "existing data kept as _before_"),
        ("copy", "volumes step", "Grafana, Qdrant, Open WebUI;", "their apps stopped first"),
        ("ops", "Test without DNS", "curl --resolve to a worker:", "sign-in, images, Grafana"),
    ]),
    ("Phase 3: cutover", ["planned: site down", "about 30-45 minutes"], [
        ("copy", "Stop mk4, copy again", "stop old, stop new, databases,", "volumes, start new, compare"),
        ("ops", "Smoke tests", "the same checks as", "in the trial run"),
        ("dns", "DNS: Contabo only", "remove mk4's record;", "www, postgres., redis. too"),
    ]),
    ("Phase 4: delete mk4", ["after a few quiet days"], [
        ("hetzner", "A last archive", "every database, also", "registry and shipping"),
        ("hetzner", "Delete the Hetzner side", "servers, mk4-edge and", "their volumes"),
        ("hetzner", "Remove what points at it", "MK4_* secrets, DNS records,", "kubeconfig, state file"),
    ]),
]


def phases():
    d = Diagram("contabo-series-phases", 1000, 700, "The move, phase by phase, and where the rollback applies")
    y, prev = 52, None
    for i, (title, sub, items) in enumerate(PHASES):
        pid = f"p{i}"
        d.node(pid, "client", 20, y, 190, 76, title, *sub)
        if prev:
            d.edge(prev, pid, kind="next", exit=(0.5, 1), entry=(0.5, 0))
        for j, (kind, it, *lines) in enumerate(items):
            d.node(f"{pid}i{j}", DO_KIND[kind], 226 + j * 256, y, 246, 76, it, *lines, align="left")
        prev = pid
        y += 96
        if i == 3:  # the rollback, between the cutover and deleting Hetzner
            d.node("rb", "security", 226, y - 4, 758, 62, "Rollback, possible until phase 4",
                   "Put mk4's record back at Cloudflare, then run start old.",
                   "Anything written on Contabo in the meantime is lost.", align="left")
            d.edge("p3i2", "rb", "if the cutover goes wrong", kind="rollback", exit=(0.5, 1),
                   entry=((226 + 2 * 256 + 123 - 226) / 758, 0))
            y += 78
    end = d.legend(y + 4, labels={"client": "Phase", "ops": "Built or run from Git", "network": "Cloudflare DNS",
                                  "data": "Migrate cluster step", "security": "Rollback", "external": "Hetzner clean-up"})
    d.h = end + 16
    return d


def main():
    for build in (architecture, phases):
        d = build()
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print("wrote", d.name, f"{d.w}x{d.h}")


if __name__ == "__main__":
    main()
