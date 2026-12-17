#!/usr/bin/env bash
# Print one group of the mk4 manifests in kubernetes/ as multi-document YAML, for kubectl apply/diff/delete -f -.
# kubernetes/ is one flat folder; the file name says which group a manifest belongs to:
#
#   site               kustomization.yaml (00-… to 85-…): the site, routing, mesh, CI accounts
#   seo-agent          seo-agent-*.yaml: SEO v4 agent service + the flow dispatcher CronJob (CI applies it since 2026-12-01)
#   flow-runs          flow-runs-*.yaml: the ServiceAccounts of the agent and its flow run pods, and the agent's right to
#                      make them. By hand, or k8s-deployments "Contabo k3s CI access"; never this repository's CI.
#
# The Lab's own manifests (the vCluster slots moks-lab-1..4, the namespace moks-lab, the tool cache and the emulator
# pool) are retired: the Ubuntu desktop on worker-4 is the only Lab (moks-cms D-444, 2026-12-18).
#
#   scripts/manifests.sh site | kubectl apply -f -
#   scripts/manifests.sh seo-agent | kubectl diff -f -
#
# The Python practice executor's manifests moved to moks-tech/practice-programming on 2026-11-16.
#
# Only the site uses kustomize (Kustomize allows one kustomization per folder). The other group is plain
# files, printed in name order, which is the order they must be applied in.
set -euo pipefail

dir="$(cd "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)/kubernetes"
group="${1:-}"

case "$group" in
  site)
    # site.json and config/ live at the repository root, outside kubernetes/ (configMapGenerator in kustomization.yaml).
    kubectl kustomize --load-restrictor=LoadRestrictionsNone "$dir"
    ;;
  seo-agent | flow-runs)
    shopt -s nullglob
    files=("$dir/$group"-*.yaml)
    [[ ${#files[@]} -gt 0 ]] || { echo "No kubernetes/$group-*.yaml files" >&2; exit 1; }
    for f in "${files[@]}"; do
      printf -- '---\n# Source: kubernetes/%s\n' "$(basename "$f")"
      cat "$f"
      printf '\n'
    done
    ;;
  *)
    echo "usage: $0 site|seo-agent|flow-runs" >&2
    exit 2
    ;;
esac
