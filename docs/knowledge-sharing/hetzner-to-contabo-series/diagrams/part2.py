#!/usr/bin/env python3
"""Figure for Part 2, content/blog/contabo-k3s-terraform-ansible-github-actions.mdx.

    python3 docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/part2.py   # writes contabo-series-build.drawio
    bash docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/export.sh     # draw.io CLI → public/images/hetzner-to-contabo-series/

Everything in it comes from k8s-deployments a5955e8: .github/workflows/create-contabo-k3s.yml, contabo-k3s/terraform,
contabo-k3s/ansible, contabo-k3s/discover-nodes.sh and deploy/minikube/istio/ingressgateway-nodeport.yaml
(see ../evidence/part2.txt). Running this overwrites hand edits to the .drawio file.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import Diagram  # noqa: E402

HERE = Path(__file__).resolve().parent


def build():
    d = Diagram("contabo-series-build", 1000, 760,
                "Building contabo-k3s: one GitHub Actions workflow, Terraform for the servers, Ansible for k3s")

    # A. The workflow ---------------------------------------------------------------------------
    d.zone("gha", "GitHub Actions: Create Contabo k3s (run by hand on master; never cancelled mid-apply)",
           20, 50, 960, 120, tone="plain")
    jobs = [
        ("j1", "Control plane job", "plan, guards, then apply", "firewall, k3s server"),
        ("j2", "Worker jobs (matrix)", "one job per worker", "k3s agent, in parallel"),
        ("j3", "Check job", "inventory = plan's nodes", "every node Ready"),
        ("j4", "Infrastructure job", "Helm stack, own state", "then the HAProxy edge"),
    ]
    for i, (id, title, *lines) in enumerate(jobs):
        d.node(id, "ops", 36 + i * 240, 88, 215, 64, title, *lines)
    for a, b in (("j1", "j2"), ("j2", "j3"), ("j3", "j4")):
        d.edge(a, b, kind="control")

    # B. Terraform ------------------------------------------------------------------------------
    d.zone("tf", "Terraform: contabo-k3s/terraform", 20, 190, 960, 120,
           tone="cluster")
    tf = [
        ("api", "external", "Contabo API", "discover-nodes.sh", "lists the servers"),
        ("inst", "compute", "contabo_instance", "takes over, reinstalls", "destroy only cancels"),
        ("pn", "network", "Private network", "one per data center", "card after a restart"),
        ("dns", "network", "Cloudflare DNS", "1 proxied A record", "per worker, no checks"),
        ("inv", "ops", "ansible_host", "inventory in the state", "no hosts file"),
    ]
    for i, (id, kind, title, *lines) in enumerate(tf):
        d.node(id, kind, 36 + i * 188, 228, 174, 64, title, *lines)
    d.edge("api", "inst", kind="sync")
    d.edge("inst", "pn", kind="control")
    d.edge("j1", "inst", "terraform apply", kind="control", exit=(0.5, 1), entry=(0.3, 0))

    # C. Ansible --------------------------------------------------------------------------------
    d.zone("an", "Ansible: contabo-k3s/ansible, run by reconcile.sh, inventory read from the Terraform state", 20, 330,
           960, 120, tone="plain")
    an = [
        ("p1", "prepare.yml", "ufw: deny by default", "SSH keys only"),
        ("p2", "private-network.yml", "restart via the API", "netplan the address"),
        ("p3", "flannel-backend.yml", "WireGuard to VXLAN", "drops flannel-wg"),
        ("p4", "k3s-ansible", "pinned to f6b040a", "k3s v1.37.2+k3s1"),
        ("p5", "edge.yml", "HAProxy on workers", "80/443 to NodePorts"),
    ]
    for i, (id, title, *lines) in enumerate(an):
        d.node(id, "ops", 36 + i * 188, 368, 174, 64, title, *lines)
    for a, b in (("p1", "p2"), ("p2", "p3"), ("p3", "p4"), ("p4", "p5")):
        d.edge(a, b, kind="control")
    d.edge("inv", "p5", "inventory", kind="control", exit=(0.5, 1), entry=(0.5, 0))

    # D. What a visitor's request goes through --------------------------------------------------
    d.zone("req", "A request today (load_balancer = \"dns\")", 20, 470, 960, 170, tone="cluster")
    path = [
        ("v", "client", 36, 100, "Visitors"),
        ("cf", "network", 156, 150, "Cloudflare", "proxy and CDN on", "SSL Full (strict)"),
        ("hp", "compute", 326, 150, "HAProxy :443", "on every worker", "send-proxy-v2"),
        ("np", "network", 496, 150, "NodePort 31443", "istio-ingressgateway", "kube-proxy to a pod"),
        ("gw", "service", 666, 150, "Istio gateway", "TLS ends here", "cert-manager, DNS-01"),
        ("app", "service", 836, 128, "Applications", "jithendar.com", "and the tools"),
    ]
    for id, kind, x, w, title, *lines in path:
        d.node(id, kind, x, 508, w, 64, title, *lines)
    for a, b in (("v", "cf"), ("cf", "hp"), ("hp", "np"), ("np", "gw"), ("gw", "app")):
        d.edge(a, b, kind="sync")
    d.text("req-note", 36, 584, 930, 48,
           "Cloudflare picks one worker's record per request and tries another when a worker does not answer; there are "
           "no health checks. master-1 (Cloud VPS 4) runs only the control plane (taint CriticalAddonsOnly); its API "
           "port 6443 answers the admin addresses only. The three workers are Cloud VPS 6 NVMe.", size=11)

    end = d.legend(660, labels={"ops": "Workflow jobs and playbooks", "external": "Contabo API",
                                "compute": "Servers and HAProxy", "network": "Network and edge",
                                "service": "In the cluster"})
    d.h = end + 16
    return d


def main():
    d = build()
    (HERE / f"{d.name}.drawio").write_text(d.xml())
    print("wrote", d.name, f"{d.w}x{d.h}")


if __name__ == "__main__":
    main()
