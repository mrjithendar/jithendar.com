# Hetzner to Contabo, Part 6: costs and lessons (evidence and figures)

Draft (status `review`): `content/blog/hetzner-to-contabo-k3s-cloud-cost-comparison.mdx`, Part 6 of the six-part series
on moving jithendar.com's k3s cluster from Hetzner Cloud (mk4) to Contabo: what the same four servers cost at Contabo,
Hetzner, AWS, DigitalOcean and Vultr, why Contabo is cheaper, what its low price cost in work, and the lessons. Parts 1
to 5 have their figures and evidence in `../hetzner-to-contabo-series/`.

## Sources

| Source | What it gave |
|---|---|
| mrjithendar/k8s-deployments | `hetzner-k3s.yaml` (mk4), `contabo-k3s/` (the new cluster), `cluster-migration/`; pull requests #50 to #79 and their workflow runs: `evidence/clusters.txt`, `evidence/migration.txt` |
| Application repositories | jithendar.com #43, practice-programming #8 and #9, moks-rag #26 to #28, monitoring #6, moks-cms #241 and #242 |
| Earlier records | the worker1 postmortem (`../worker1-oom`), Hetzner's `primary_ip_limit` error of 28 November |
| Price pages, price files and APIs | Contabo, Hetzner, Vultr (public plans API), DigitalOcean, AWS Lightsail docs, AWS's public EC2, EBS and VPC price files for Frankfurt, the ECB reference rate: `evidence/prices.txt`, read 30 November 2026, 13:25-13:45 UTC |

No addresses, server or instance ids, or account details are in the evidence.

## Not known yet (Todo items in the article)

1. **Real bills.** Contabo's figures are list prices: the 24-month rate its page shows (with the visitor's country's
   tax) and the higher price it shows crossed out beside it. mk4's €46.95 leaves out its volumes. Replace both with the
   invoices, then update `diagrams/costs.py` and rebuild.
2. **Measurements.** A week of CPU steal per worker (`node_cpu_seconds_total`, `mode="steal"`) and the site's response
   times before and after the cutover.
3. **Prices change.** Re-read them on the day the article is published.

## Figures

`diagrams/costs.py` adds up the price lines (run it to print the article's cost table). `diagrams/build_diagrams.py`
(standard library only, with the shared `drawio_model.py` writer) draws the figures from it, and `diagrams/export.sh`
(draw.io desktop CLI, light theme) exports them to `public/images/hetzner-to-contabo/`:

| Figure | Shows |
|---|---|
| `hetzner-to-contabo-costs` | the same four servers' monthly cost at each provider, as bars; the cover image |
| `hetzner-to-contabo-why` | what went wrong on mk4, what Contabo changes, and what its low price costs |

The before/after and phase figures this folder used to have are Part 1's now (`contabo-series-architecture`,
`contabo-series-phases`).

```bash
python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/costs.py
python3 docs/knowledge-sharing/hetzner-to-contabo/diagrams/build_diagrams.py
DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io bash docs/knowledge-sharing/hetzner-to-contabo/diagrams/export.sh
```
