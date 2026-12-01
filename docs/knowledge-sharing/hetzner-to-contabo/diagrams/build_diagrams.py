#!/usr/bin/env python3
"""Figures for content/blog/hetzner-to-contabo-k3s-cloud-cost-comparison.mdx, Part 6 of the Hetzner to Contabo series
(prices read 30 November 2026). The before/after and phase figures are Part 1's, in ../../hetzner-to-contabo-series.

    python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/build_diagrams.py   # writes the .drawio files
    bash docs/knowledge-sharing/hetzner-to-contabo/diagrams/export.sh              # draw.io CLI → public/images/hetzner-to-contabo/

If you edit a .drawio file by hand, run only export.sh afterwards. Running this script overwrites the edits.

Prices come from costs.py (which reads ../evidence/prices.txt), cluster sizes from ../evidence/clusters.txt. When the
invoices arrive, update costs.py and rebuild.
"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from costs import ROWS, eur  # noqa: E402
from drawio_model import ARROWS, KINDS, TEXT, Diagram  # noqa: E402

ARROWS["answer"] = ("#0f766e", 1.5, "8 4", "What Contabo changes")

HERE = Path(__file__).resolve().parent
RED, GREY, GREY_FILL = "#b91c1c", "#64748b", "#e2e8f0"
GREEN, GREEN_FILL, BLUE, BLUE_FILL = "#047857", "#bbf7d0", "#1d4ed8", "#bfdbfe"
AMBER, AMBER_FILL, VIOLET, VIOLET_FILL = "#b45309", "#fde68a", "#6d28d9", "#ddd6fe"


# 2. What the same four servers cost ---------------------------------------------------------------
COLOURS = {"contabo": (GREEN_FILL, GREEN), "mk4": (GREY_FILL, GREY), "hetzner": (BLUE_FILL, BLUE),
           "other": (VIOLET_FILL, VIOLET), "aws": (AMBER_FILL, AMBER)}


def family(id):
    return {"contabo-24": "contabo", "contabo-short": "contabo", "mk4": "mk4"}.get(id) or \
        ("hetzner" if id.startswith("hetzner") else "aws" if id in ("lightsail", "ec2", "ec2-arm") else "other")


def costs():
    d = Diagram("hetzner-to-contabo-costs", 1000, 800, "What the same four servers cost a month (list prices, 30 November 2026)")
    x0, x1, scale_max = 330, 860, 1000

    def bx(euros):
        return round(x0 + euros / scale_max * (x1 - x0))

    ya = 64
    d.rect("axis", x0, ya + 18, x1 - x0, 2, GREY)
    for e in range(0, scale_max + 1, 200):
        d.rect(f"t{e}", bx(e) - 1, ya + 14, 2, 10, GREY)
        d.text(f"t{e}-t", bx(e) - 30, ya - 4, 60, 16, f"€{e}", size=11, align="center")
    base = eur("EUR", ROWS[0][3])
    y = ya + 38
    for id, label, currency, amount, servers, note in ROWS:
        fill, stroke = COLOURS[family(id)]
        value = eur(currency, amount)
        d.text(f"{id}-l", 20, y, 300, 34, f"<b>{escape(label)}</b><br>{escape(servers)}", color=TEXT, size=11)
        d.rect(f"{id}-b", x0, y + 6, max(3, bx(value) - x0), 22, fill, stroke)
        native = f"€{amount:,.2f}" if currency == "EUR" else f"${amount:,.0f} ≈ €{value:,.0f}"
        times = "" if id == "contabo-24" else f", {value / base:.1f}×"
        d.text(f"{id}-v", bx(value) + 8, y + 9, 1000 - 20 - bx(value) - 8, 18, f"<b>{native}</b>{times}", color=TEXT, size=11)
        y += 46
    # key
    yk = y + 4
    d.text("key-t", 20, yk, 80, 18, "<b>Key</b>", color=TEXT)
    kx = 80
    for fam, text in (("contabo", "Contabo"), ("mk4", "mk4 today: smaller"), ("hetzner", "Hetzner, same size"),
                      ("other", "Vultr, DigitalOcean"), ("aws", "AWS")):
        fill, stroke = COLOURS[fam]
        d.rect(f"k-{fam}", kx, yk + 2, 22, 14, fill, stroke)
        d.text(f"k-{fam}-t", kx + 28, yk, 150, 18, escape(text), size=11)
        kx += 40 + len(text) * 6.5
    d.text("notes", 20, yk + 30, 960, 90,
           "Same size: a 4 vCPU / 8 GB control plane and three 6 vCPU / 12 GB workers, or the next size up where a provider "
           "has none. Contabo includes its private network (€2.73 per server); the others include one. Contabo's rate "
           "is for a 24-month term with your country's tax; the crossed-out rate is the higher price its page shows "
           "beside it. Hetzner is before VAT, and its CX and CAX lines are listed as not available. AWS, DigitalOcean "
           "and Vultr are US dollars before tax, at the ECB rate of 1.0957. EC2: 730 hours, 100 GB gp3 per server and "
           "four public IPv4 addresses. mk4 is shown for reference: 14 vCPU and 28 GB, not the same size.",
           size=11)
    d.h = yk + 130
    return d


# 3. Why I left mk4, and what cheap costs --------------------------------------------------------------
CAUSES = [
    ("c1", "Out of memory", "28 Nov: worker1 NotReady for 11 minutes;", "then a site pod stayed Pending:", "no node had 1.25 GiB to give"),
    ("c2", "No room to add a node", "Hetzner's project limit: 10 primary IPs,", "all 10 in use (4 servers × 2, the", "load balancer × 2)"),
    ("c3", "Growing got expensive", "CX and CAX: listed as not available;", "what you can order: CPX32,", "4 vCPU and 8 GB for €30.49"),
    ("c4", "Paying for what I use", "mk4: 14 vCPU and 28 GB", "for €46.95 a month", ""),
]
ANSWERS = [
    ("a1", "12 GB per worker", "44 GB in the cluster instead of 28;", "8 GB on the control plane", ""),
    ("a2", "No load balancer to feed", "Cloudflare round-robin DNS points", "at the workers; one IPv4 each,", "in the server's price"),
    ("a3", "6 vCPU and 12 GB for €6-7.50", "Cloud VPS 6, the workers' plan", "(€6.00 on a 24-month term)", ""),
    ("a4", "22 vCPU and 44 GB", "for €33.32-38.92 a month,", "private network included", ""),
]
COSTS = [
    ("x1", "Shared CPU", "vCPUs are oversold; others report", "CPU steal at busy times"),
    ("x2", "Contracts, not hours", "1 to 24 months; deleting a server", "only cancels it at the term's end"),
    ("x3", "Paid private network", "€2.73 per server; its card came", "only after a reinstall"),
    ("x4", "A thin API", "the workers' plan is not in its table;", "its Terraform provider lists no servers"),
    ("x5", "No load balancer", "round-robin DNS has no health", "checks of its own"),
    ("x6", "Capped ports", "200 Mbit/s (VPS 4) and 300 Mbit/s", "(VPS 6), traffic not metered"),
]


def why():
    d = Diagram("hetzner-to-contabo-why", 960, 720, "What Contabo fixed for me, and what its low price costs")
    d.text("hc", 20, 46, 400, 18, "<b>What went wrong on mk4 (Hetzner)</b>", color=TEXT)
    d.text("ha", 540, 46, 400, 18, "<b>On Contabo</b>", color=TEXT)
    y = 72
    for (cid, ct, *cl), (aid, at, *al) in zip(CAUSES, ANSWERS):
        d.node(cid, "security", 20, y, 380, 80, ct, *[l for l in cl if l], align="left")
        d.node(aid, "compute", 540, y, 400, 80, at, *[l for l in al if l], align="left")
        d.edge(cid, aid, kind="answer", exit=(1, 0.5), entry=(0, 0.5))
        y += 94
    d.zone("costs", "What the low price costs (my experience during the move, and others' reports)", 20, y + 8, 920, 200, tone="risk")
    for i, (xid, xt, *xl) in enumerate(COSTS):
        col, row = i % 3, i // 3
        d.node(xid, "optional", 36 + col * 302, y + 40 + row * 80, 286, 68, xt, *xl, align="left")
    d.legend(y + 224, labels={"security": "What went wrong", "compute": "Contabo", "optional": "Trade-off"})
    return d


def main():
    for build in (costs, why):
        d = build()
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print("wrote", d.name)


if __name__ == "__main__":
    main()
