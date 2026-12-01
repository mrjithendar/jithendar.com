# Hetzner to Contabo (30 November 2026): evidence and figures

Draft (status `review`, written 2026-11-30): `content/blog/hetzner-to-contabo-k3s-cloud-cost-comparison.mdx`, why
jithendar.com's k3s cluster is moving from Hetzner Cloud (mk4) to Contabo, what the same four servers cost at Hetzner,
AWS, DigitalOcean and Vultr, and what Contabo's price has cost so far. Written while the move is under way.

## Sources

| Source | What it gave |
|---|---|
| mrjithendar/k8s-deployments | `hetzner-k3s.yaml` (mk4), `contabo-k3s/` (the new cluster), `cluster-migration/README.md` (the phases); pull requests #50 to #78 and their workflow runs: `evidence/clusters.txt`, `evidence/migration.txt` |
| Application repositories | jithendar.com #43, practice-programming #8 and #9, moks-rag #26, monitoring #6, moks-cms #241 |
| Earlier records | the worker1 postmortem (`../worker1-oom`), Hetzner's `primary_ip_limit` error of 28 November |
| Price pages, price files and APIs | Contabo, Hetzner, Vultr (public plans API), DigitalOcean, AWS Lightsail docs, AWS's public EC2, EBS and VPC price files for Frankfurt, the ECB reference rate: `evidence/prices.txt`, read 30 November 2026, 13:25-13:45 UTC |

No addresses, server or instance ids, or account details are in the evidence.

## Not known yet (Todo items in the article)

1. **The owner's own reasons.** "Why I'm leaving mk4" is built from what the records show; the owner confirms or
   corrects it, and adds why OVHcloud (#50) was dropped the next morning.
2. **Real bills.** Contabo's figures are list prices: the 24-month rate its page shows (with the visitor's country's
   tax) and the higher price it shows crossed out beside it. The servers are on 1-month terms. mk4's €46.95 leaves
   out its volumes. Replace both with the invoices, then update `diagrams/costs.py` and rebuild.
3. **The cutover.** On 30 November the platform install on Contabo was still blocked by a Helm release left behind by
   the first apply, and phases 1 to 4 had not started. Update `STEPS` in `build_diagrams.py` and the article's
   "Where the move stands" as they happen.
4. **Measurements.** A week of CPU steal per worker (`node_cpu_seconds_total`, `mode="steal"`), the site's response
   times before and after, and the first Contabo invoice.
5. **Prices change.** Re-read them on the day the article is published.

## Figures

`diagrams/costs.py` adds up the price lines (run it to print the article's cost table). `diagrams/build_diagrams.py`
(standard library only, with the shared `drawio_model.py` writer) draws the figures from it, and `diagrams/export.sh`
(draw.io desktop CLI, light theme) exports them to `public/images/hetzner-to-contabo/`:

| Figure | Shows |
|---|---|
| `hetzner-to-contabo-overview` | mk4 and the Contabo cluster side by side, with sizes and prices; the cover image |
| `hetzner-to-contabo-costs` | the same four servers' monthly cost at each provider, as bars |
| `hetzner-to-contabo-why` | what went wrong on mk4, what Contabo changes, and what its low price costs |
| `hetzner-to-contabo-steps` | the migration's phases and where each step stood on 30 November, 13:45 UTC |

```bash
python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/costs.py
python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/build_diagrams.py
DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io bash docs/knowledge-sharing/hetzner-to-contabo/diagrams/export.sh
```
