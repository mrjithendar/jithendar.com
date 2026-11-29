#!/usr/bin/env bash
# Create (or rotate) the SEO v3 agent's Secret in namespace jithendar and give the site the matching tokens.
#   KUBE_CONTEXT=mk4 scripts/create-seo-agent-secrets.sh
#   (kube context: KUBE_CONTEXT=<name>, else the current context with a confirmation prompt; scripts/lib/kube-context.sh)
# Writes:
#   jithendar/seo-agent-env       SEO_AGENT_TOKEN, SEO_AGENT_CALLBACK_TOKEN (other keys are kept)
#   jithendar/jithendar-com-env   SEO_AGENT_TOKEN, SEO_AGENT_CALLBACK_TOKEN (other keys are kept)
# No model provider key: every model call goes through LiteLLM (moks-cms D-110), and LiteLLM's keys (LITELLM_API_KEY,
# LITELLM_ASK_API_KEY) are written into seo-agent-env by moks-rag scripts/issue-litellm-keys.sh. Both Secrets are only
# patched, so neither script removes the other's keys. Two different random tokens: one per direction.
# Nothing is printed, written to disk or committed; secrets travel on stdin only. Restart commands are printed.
set -euo pipefail
# shellcheck source=/dev/null
source "$(dirname -- "${BASH_SOURCE[0]}")/lib/kube-context.sh"
NS=jithendar
k() { kubectl -n "$NS" "$@"; }

k get secret jithendar-com-env >/dev/null
agent_token=$(openssl rand -hex 32)
callback_token=$(openssl rand -hex 32)
tokens() { AT="$agent_token" CT="$callback_token" python3 -c 'import json, os; print(json.dumps({"stringData": {
  "SEO_AGENT_TOKEN": os.environ["AT"], "SEO_AGENT_CALLBACK_TOKEN": os.environ["CT"]}}))'; }

if k get secret seo-agent-env >/dev/null 2>&1; then
  tokens | k patch secret seo-agent-env --type merge --patch-file /dev/stdin >/dev/null
else
  AT="$agent_token" CT="$callback_token" python3 -c 'import json, os; print(json.dumps({
    "apiVersion": "v1", "kind": "Secret", "type": "Opaque",
    "metadata": {"name": "seo-agent-env", "namespace": "jithendar", "labels": {"app.kubernetes.io/part-of": "jithendar-com"}},
    "stringData": {"SEO_AGENT_TOKEN": os.environ["AT"], "SEO_AGENT_CALLBACK_TOKEN": os.environ["CT"]}}))' \
    | k create -f - >/dev/null
fi

tokens | k patch secret jithendar-com-env --type merge --patch-file /dev/stdin >/dev/null
unset agent_token callback_token

echo "Stored seo-agent-env and the site's SEO_AGENT_TOKEN / SEO_AGENT_CALLBACK_TOKEN in $NS. Give every reader the new"
echo "values (run pods have their own copy, moks-cms D-114):"
echo "  scripts/create-flow-runner-secrets.sh"
echo "  kubectl -n $NS rollout restart deploy/seo-agent deploy/jithendar-com deploy/jithendar-com-worker"
