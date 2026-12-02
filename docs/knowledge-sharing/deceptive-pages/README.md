# Google Safe Browsing "Deceptive pages" on jithendar.com (2 December 2026)

Evidence and figures for `content/blog/deceptive-pages-safe-browsing-postmortem-jithendar-com.mdx`. Search Console
listed "Deceptive pages" for jithendar.com with no sample URLs. Six sign-in pages of self-hosted tools (Argo CD, Kiali,
Open WebUI, LiteLLM, Qdrant's Web UI, the Docling Playground) answered anyone on paths of the domain. Cloudflare Access
went in front of 13 admin paths at 04:30 UTC (Zero Trust application; k8s-deployments #88 for the gateway's list).

## evidence/

Everything was collected on 2 December 2026, read-only, from outside the cluster unless noted. Cloudflare IDs, the AUD
tag, the service token's ID, server addresses and my email address are left out; `<team>` stands for the Zero Trust
team name.

| File | What | How |
|---|---|---|
| `search-console.txt` | The Security issues page as it read at 03:28, and every security message for jithendar.com in my inbox since 2023 (dates, subjects, sample URLs) | Search Console; Gmail search for `from:sc-noreply@google.com` |
| `safe-browsing.txt` | Google's Safe Browsing status for the domain, paths and www, before and after; other domains for comparison; what the fields seem to mean | The JSON behind the Transparency Report's site status page |
| `paths-before.txt` | What anyone got from every admin path at 03:29, each page's title, and how each tool signs people in | `curl` through Cloudflare, no cookies |
| `ruled-out.txt` | Third-party scripts, the sitemap, robots.txt, open-redirect tests, the site's own sign-in page | `curl` |
| `exposure.txt` | When each route went public and when Access was built, from the edge chart's history; #88 and its deployment | `git log -S` in k8s-deployments, `gh`, `helm list` |
| `paths-after.txt` | Every admin path, the APIs under them and look-alike site paths after Access; the Access application's settings | `curl`; Zero Trust dashboard |
| `www.txt` | www.jithendar.com's 522, why (record left on the old server), and the 308 after the fix | `curl`, `dig`, the Contabo Terraform, the gateway certificate |

## diagrams/

`build_diagrams.py` writes the four `.drawio` files from the evidence above (`drawio_model.py` is the shared writer from
`../k3s-restart-loop`). `export.sh` renders them with the draw.io desktop CLI into `public/images/deceptive-pages/`:

```bash
python3 docs/knowledge-sharing/deceptive-pages/diagrams/build_diagrams.py
DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io bash docs/knowledge-sharing/deceptive-pages/diagrams/export.sh
```

| Figure | Shows |
|---|---|
| `deceptive-pages-before-after` (cover) | The request path before and after Cloudflare Access, and the blog unchanged |
| `deceptive-pages-why` | How a genuine self-hosted login matches Google's definition of social engineering, and what the listing does |
| `deceptive-pages-timeline` | Which sign-in pages were public from 8 November, Access built and off, and the nine events of 2 December |
| `deceptive-pages-followups` | Causes and the follow-up for each |

When a follow-up lands (the gateway's token check, the review, the scheduled status check), update the article's
"Where things stand" and Follow-ups table and `FIXES` in `build_diagrams.py`, then rebuild.
