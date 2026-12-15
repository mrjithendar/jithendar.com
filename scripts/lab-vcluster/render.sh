#!/usr/bin/env bash
# Render the lab's vCluster template (moks-cms D-302, KAN-130) for ConfigMap seo-agent-lab-jobs, key vcluster.yaml:
#   scripts/lab-vcluster/render.sh > /tmp/vcluster.yaml
# then paste it, indented, under `vcluster.yaml: |` in kubernetes/seo-agent-40-seo-agent.yaml
# (scripts/tests/test_lab_vcluster.py checks what is there). Needs helm and python3 with PyYAML.
# The config Secret's data is turned into stringData, so the agent can put each run's name into it.
set -euo pipefail
here="$(cd "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
helm template lab-vc-run vcluster --repo https://charts.loft.sh --version 0.38.0 --namespace moks-lab-1 -f "$here/values.yaml" |
  python3 -c '
import base64, sys, yaml
def block(dumper, value):
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style="|" if "\n" in value else None)
yaml.SafeDumper.add_representer(str, block)
docs = [d for d in yaml.safe_load_all(sys.stdin) if d]
for d in docs:
    if d["kind"] == "Secret" and "data" in d:
        d["stringData"] = {k: base64.b64decode(v).decode() for k, v in d.pop("data").items()}
yaml.safe_dump_all(docs, sys.stdout, sort_keys=False, width=1000)
'
