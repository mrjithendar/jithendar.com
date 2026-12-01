#!/usr/bin/env python3
"""Figure for Part 4, content/blog/github-actions-k3s-ssh-tunnel-serviceaccount-rbac.mdx: how a GitHub Actions job
reaches the Kubernetes API, on mk4 (before) and on the Contabo cluster (now), and the workflow that hands out the keys.

    python3 docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/part4.py   # writes contabo-series-ci-access.drawio
    bash docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/export.sh     # draw.io CLI → public/images/...

Sources: ../evidence/part4.txt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, Diagram  # noqa: E402

HERE = Path(__file__).resolve().parent
ARROWS["blocked"] = ("#b91c1c", 1.5, "3 3", "Refused by the firewall")


def ci_access():
    d = Diagram("contabo-series-ci-access", 1000, 690,
                "How a GitHub Actions job reaches the Kubernetes API: mk4 before, the Contabo cluster now")

    # Before ---------------------------------------------------------------------------------------
    d.zone("before", "Before: mk4 on Hetzner", 20, 48, 960, 124)
    d.node("old-secrets", "security", 40, 84, 260, 74, "Repository secrets, variables",
           "MK4_API_SERVER, MK4_CA_DATA,", "MK4_CI_APPLY_TOKEN, set from", "a laptop (setup-ci-applier.sh)")
    d.node("old-runner", "client", 340, 92, 210, 58, "GitHub Actions job", "kubeconfig from MK4_* values")
    d.node("old-api", "compute", 640, 84, 320, 74, "mk4 API: public address, :6443",
           "hetzner-k3s.yaml: allowed_networks", "api: 0.0.0.0/0 (TLS + token only)")
    d.edge("old-secrets", "old-runner", kind="control")
    d.edge("old-runner", "old-api", "HTTPS, token", kind="sync")

    # Now ------------------------------------------------------------------------------------------
    d.zone("now", "Now: contabo-k3s on Contabo", 20, 192, 960, 252)
    d.node("new-secrets", "security", 40, 236, 260, 82, "Repository secrets",
           "CONTABO_K3S_SSH_KEY, _SSH_HOST,", "CONTABO_K3S_CA_DATA and one", "token per ServiceAccount")
    d.node("new-runner", "client", 340, 236, 210, 82, "GitHub Actions job",
           "action contabo-k3s-api", "kubeconfig: 127.0.0.1:16443", "kubectl auth whoami")
    d.node("ufw", "network", 340, 354, 210, 74, "Straight to :6443", "refused: ufw admits", "only ADMIN_CIDRS")
    d.zone("master", "master-1, the control plane", 620, 212, 348, 220, corner="right")
    d.node("sshd", "security", 636, 240, 316, 74, "sshd :22, user kube-tunnel",
           "key: restrict, port-forwarding,", "permitopen 127.0.0.1:6443, nologin")
    d.node("api", "compute", 636, 340, 140, 74, "k3s API", "127.0.0.1:6443", "TLS: CA_DATA")
    d.node("rbac", "security", 808, 340, 144, 74, "ServiceAccount", "and its Role, one", "per repository")
    d.edge("new-secrets", "new-runner", kind="control")
    d.edge("new-runner", "sshd", "SSH -L 16443", kind="sync", exit=(1, 0.45), entry=(0, 0.45))
    d.edge("sshd", "api", kind="sync", exit=(70 / 316, 1), entry=(0.5, 0))
    d.edge("api", "rbac", kind="sync")
    d.edge("new-runner", "ufw", "direct", kind="blocked")

    # The workflow that hands out keys and tokens ------------------------------------------------------
    d.zone("access", "Contabo k3s CI access: run by hand in k8s-deployments; writes what the jobs above use",
           20, 464, 960, 140)
    steps = [
        ("s1", "1. New tunnel key", "ssh-keygen -t ed25519", "api-tunnel.yml: only this key"),
        ("s2", "2. RBAC from each repo", "files listed in ci-access.yml,", "applied as cluster-admin"),
        ("s3", "3. Tokens, tested", "<sa>-token Secrets, whoami", "through kube-tunnel"),
        ("s4", "4. Secrets into repos", "GitHub App token, limited", "to those repositories"),
    ]
    x = 40
    for id, title, *lines in steps:
        d.node(id, "ops", x, 506, 215, 74, title, *lines)
        x += 230
    for a, b in (("s1", "s2"), ("s2", "s3"), ("s3", "s4")):
        d.edge(a, b, kind="control")
    # Step 4 writes the secrets the deploy jobs read: up between the two zones, then into the secrets box.
    d.edge("s4", "new-secrets", "writes", kind="control", exit=(0.5, 0), entry=(0.5, 1),
           via=[(837.5, 454), (170, 454)])

    d.legend(624, labels={"client": "CI job", "security": "Identity and keys", "compute": "Kubernetes API",
                          "network": "Firewall", "ops": "CI access workflow"})
    return d


def main():
    for build in (ci_access,):
        d = build()
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print("wrote", d.name, f"{d.w}x{d.h}")


if __name__ == "__main__":
    main()
