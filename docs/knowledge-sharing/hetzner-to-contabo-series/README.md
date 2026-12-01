# Hetzner → Contabo series: figures and evidence

Sources for the six-part series on moving jithendar.com's k3s cluster from Hetzner (mk4) to Contabo:

| Part | Article | Figures | Evidence |
|---|---|---|---|
| 1 | `content/blog/hetzner-to-contabo-k3s-migration-plan.mdx` | `contabo-series-architecture`, `contabo-series-phases` | `evidence/part1.txt` |
| 2 | `content/blog/contabo-k3s-terraform-ansible-github-actions.mdx` | `contabo-series-build` | `evidence/part2.txt` |
| 3 | `content/blog/multi-arch-docker-images-github-actions-native-runners.mdx` | `contabo-series-multiarch` | `evidence/part3.txt` |
| 4 | `content/blog/github-actions-k3s-ssh-tunnel-serviceaccount-rbac.mdx` | `contabo-series-ci-access` | `evidence/part4.txt` |
| 5 | `content/blog/k3s-cluster-migration-postgres-cutover.mdx` | `contabo-series-migration` | `evidence/part5.txt` |
| 6 | `content/blog/hetzner-to-contabo-k3s-cloud-cost-comparison.mdx` | `hetzner-to-contabo-costs`, `hetzner-to-contabo-why` | `../hetzner-to-contabo/evidence/` |

Part 6 (what the cluster costs, and what the move taught me) keeps its own folder, `../hetzner-to-contabo/`: the price
evidence, `costs.py` and its two figures. Its list prices get replaced with real invoices after a month on Contabo.

Each evidence file maps every fact, number and quoted line in its article to where it came from: a file in one of the
repositories at a given commit, or a GitHub Actions run and the log line. Addresses, instance ids, account ids, the state
bucket's name and key file names are left out.

## Rebuilding the figures

```bash
cd docs/knowledge-sharing/hetzner-to-contabo-series/diagrams
for n in 1 2 3 4 5; do python3 part$n.py; done   # writes the .drawio files; fails if a label does not fit its box
./export.sh                                       # draw.io desktop CLI: public/images/hetzner-to-contabo-series/*.svg and *.png
```

`drawio_model.py` is the same small writer the other knowledge-sharing folders use, so the figures share one palette,
shape set and legend. `export.sh` needs the draw.io desktop app (`DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io`
on macOS).
