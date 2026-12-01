#!/usr/bin/env python3
"""What the Contabo cluster's four servers cost at each provider, from the list prices in ../evidence/prices.txt.

    python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/costs.py   # prints the table the article repeats

The cluster: one control plane with 4 vCPU and 8 GB, three workers with 6 vCPU and 12 GB, 100 GB of disk each.
Where a provider has no 6 vCPU / 12 GB size, the workers get the next size that has at least as many vCPUs and at
least as much memory. Prices were read on 30 November 2026. Hours per month: 730 for AWS EC2 (billed by the hour,
no cap); the others are their monthly prices. US dollars become euros at the ECB reference rate of 27 November 2026.
build_diagrams.py draws the cost figure from ROWS, so the figure and the article cannot disagree.
"""

USD_PER_EUR = 1.0957  # ECB euro foreign exchange reference rate, 27 November 2026
EC2_HOURS = 730

# AWS EC2, EU (Frankfurt), on-demand Linux, from the price list file published 2026-11-24
EC2 = {"c7i.xlarge": 0.2037, "c7i.2xlarge": 0.4074, "c7g.xlarge": 0.1649, "c7g.2xlarge": 0.3298}
GP3_USD_PER_GB_MONTH = 0.0952  # EBS gp3, EU (Frankfurt)
IPV4_USD_PER_HOUR = 0.005      # public IPv4 address in use, EU (Frankfurt)


def ec2(master, worker):
    compute = (EC2[master] + 3 * EC2[worker]) * EC2_HOURS
    disks = 4 * 100 * GP3_USD_PER_GB_MONTH
    addresses = 4 * IPV4_USD_PER_HOUR * EC2_HOURS
    return compute + disks + addresses


# id, label, currency, monthly total, what the four servers are, note
ROWS = [
    ("contabo-24", "Contabo, 24-month rate", "EUR", 4.40 + 3 * 6.00 + 4 * 2.73,
     "Cloud VPS 4 + 3 × Cloud VPS 6, private network", "the rate contabo.com shows, with your country's tax"),
    ("contabo-short", "Contabo, crossed-out rate", "EUR", 5.50 + 3 * 7.50 + 4 * 2.73,
     "the same servers", "the higher price shown crossed out beside it"),
    ("mk4", "Hetzner mk4 today (smaller)", "EUR", 6.49 + 3 * 10.99 + 7.49,
     "CAX11 + 3 × CAX21 + load balancer LB11", "14 vCPU and 28 GB, not the same size"),
    ("hetzner-cx", "Hetzner CX (x86)", "EUR", 8.99 + 3 * 16.49,
     "CX33 + 3 × CX43", "listed as not available"),
    ("hetzner-cax", "Hetzner CAX (Arm)", "EUR", 10.99 + 3 * 21.49,
     "CAX21 + 3 × CAX31", "listed as not available"),
    ("hetzner-cpx", "Hetzner CPX (x86)", "EUR", 30.49 + 3 * 59.49,
     "CPX32 + 3 × CPX42", "the line you can order"),
    ("vultr", "Vultr Regular Performance", "USD", 40 + 3 * 80,
     "vc2-4c-8gb + 3 × vc2-6c-16gb", ""),
    ("do", "DigitalOcean Basic", "USD", 48 + 3 * 96,
     "4 vCPU / 8 GiB + 3 × 8 vCPU / 16 GiB", ""),
    ("lightsail", "AWS Lightsail", "USD", 84 + 3 * 164,
     "Xlarge-16GB + 3 × 2Xlarge-32GB", ""),
    ("ec2-arm", "AWS EC2 Graviton (Arm)", "USD", ec2("c7g.xlarge", "c7g.2xlarge"),
     "c7g.xlarge + 3 × c7g.2xlarge", "+ 400 GB gp3, 4 public IPv4"),
    ("ec2", "AWS EC2 (x86)", "USD", ec2("c7i.xlarge", "c7i.2xlarge"),
     "c7i.xlarge + 3 × c7i.2xlarge", "+ 400 GB gp3, 4 public IPv4"),
]


def eur(currency, amount):
    return amount if currency == "EUR" else amount / USD_PER_EUR


def main():
    base = eur("EUR", ROWS[0][3])
    for id, label, currency, amount, servers, note in ROWS:
        native = f"€{amount:,.2f}" if currency == "EUR" else f"${amount:,.2f}"
        print(f"{label:30} {native:>10}  ≈ €{eur(currency, amount):>8,.2f}  {eur(currency, amount) / base:5.1f}×  {servers}"
              + (f"  ({note})" if note else ""))


if __name__ == "__main__":
    main()
