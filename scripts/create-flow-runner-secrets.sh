#!/usr/bin/env bash
# The credentials of the flow run pods (moks-cms D-114), as Secret jithendar-runs/flow-runner-secrets. Each key is a file
# in the pod, never an environment variable of its spec.
#   KUBE_CONTEXT=mk4 scripts/create-flow-runner-secrets.sh
#   (kube context: KUBE_CONTEXT=<name>, else the current context with a confirmation prompt; scripts/lib/kube-context.sh)
# Copied from namespace jithendar, only what a run uses (a Secret cannot be read across namespaces):
#   DATABASE_URL              postgres-db-credentials / uri                    required
#   SEO_AGENT_CALLBACK_TOKEN  seo-agent-env                                    required
#   LITELLM_API_KEY           seo-agent-env                                    required
#   SEO_AGENT_DATABASE_URL    seo-agent-db-credentials / uri                   when it exists
#   SEO_AGENT_SETTINGS_KEY    seo-agent-env                                    when set
#   RAG_API_URL, RAG_BEARER_TOKEN   seo-agent-rag                              when it exists
# Not copied: SEO_AGENT_TOKEN (a run serves nothing), Ask the Blog's LiteLLM key, any provider key.
# Run it again after one of them is rotated; pods that start afterwards use the new value. The namespace must exist
# (scripts/manifests.sh flow-runs | kubectl apply -f -). Nothing is printed, written to disk or committed.
set -euo pipefail
# shellcheck source=/dev/null
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/kube-context.sh"

kubectl get namespace jithendar-runs >/dev/null
sources=$(kubectl -n jithendar get secret postgres-db-credentials seo-agent-env seo-agent-db-credentials seo-agent-rag --ignore-not-found -o json)
printf '%s' "$sources" | python3 -c '
import base64, json, sys
got = json.load(sys.stdin)
items = got["items"] if got.get("kind") == "List" else [got]
data = {i["metadata"]["name"]: i.get("data") or {} for i in items}
wanted = [("DATABASE_URL", "postgres-db-credentials", "uri", True),
          ("SEO_AGENT_CALLBACK_TOKEN", "seo-agent-env", "SEO_AGENT_CALLBACK_TOKEN", True),
          ("LITELLM_API_KEY", "seo-agent-env", "LITELLM_API_KEY", True),
          ("SEO_AGENT_DATABASE_URL", "seo-agent-db-credentials", "uri", False),
          ("SEO_AGENT_SETTINGS_KEY", "seo-agent-env", "SEO_AGENT_SETTINGS_KEY", False),
          ("RAG_API_URL", "seo-agent-rag", "RAG_API_URL", False),
          ("RAG_BEARER_TOKEN", "seo-agent-rag", "RAG_BEARER_TOKEN", False)]
out, missing = {}, []
for name, secret, key, required in wanted:
    value = data.get(secret, {}).get(key)
    if value and base64.b64decode(value):
        out[name] = value
    elif required:
        missing.append(f"jithendar/{secret} has no {key}")
if missing:
    sys.exit("; ".join(missing))
json.dump({"apiVersion": "v1", "kind": "Secret", "type": "Opaque", "data": out,
           "metadata": {"name": "flow-runner-secrets", "namespace": "jithendar-runs", "labels": {"app.kubernetes.io/part-of": "jithendar-com"}}}, sys.stdout)
print("Keys: " + ", ".join(out), file=sys.stderr)
' | kubectl apply -f - >/dev/null
unset sources
echo "Stored jithendar-runs/flow-runner-secrets."
