#!/usr/bin/env bash
# Check the Lab's isolation on a cluster where the lab group is applied (moks-cms D-440 on worker-4; Jira KAN-188, KAN-191):
#
#   KUBE_CONTEXT=<context> scripts/lab-isolation-verify.sh            read-only: grants and server dry-runs
#   KUBE_CONTEXT=<context> scripts/lab-isolation-verify.sh --live     also creates, verifies and deletes one Lab Job,
#                                                                     one ClusterIP Service and two GUI Jobs in moks-lab
#
# What it runs, from scripts/tests/fixtures/lab-isolation/cases.yaml (synthetic, no real data):
#   1. kubectl auth can-i for each identity (operator, reader, executor, the agent): what each may and may not do;
#   2. kubectl create --dry-run=server of every case, as the operator or as you: allowed cases are admitted, denied
#      ones refused for the reason they name (a policy's message, or RBAC's "cannot"). A dry-run runs authorization and
#      admission and stores nothing;
#   3. until Phase 20, seo-agent's three Lab Job templates as Pods in jithendar (moks-lab-jithendar-pods): admitted
#      when pinned to worker-4, refused unpinned or privileged (server dry-run, as you);
#   4. with --live, as the operator: the allowed Job runs to completion on worker-4 and
#      is deleted; the ClusterIP Service is created, read back and deleted; a second GUI Job gets no pod while the
#      first runs ("exceeded quota"), and both are deleted.
# Needs cluster-admin (it impersonates the Lab identities with --as), PyYAML, and the lab group applied:
#   scripts/manifests.sh lab | kubectl apply -f -
# Prints one line per check and a summary; exits 1 if any check failed. Paste the output into KAN-191.
set -euo pipefail

here="$(cd "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
live=0
case "${1:-}" in
  "") ;;
  --live) live=1 ;;
  *) echo "usage: $0 [--live]" >&2; exit 2 ;;
esac

# shellcheck source=/dev/null
source "$here/lib/kube-context.sh"

ns=moks-lab
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
passed=0
failed=0

ok() { passed=$((passed + 1)); printf 'PASS  %s\n' "$1"; }
bad() { failed=$((failed + 1)); printf 'FAIL  %s\n' "$1"; [[ -z "${2:-}" ]] || printf '      %s\n' "${2//$'\n'/ }"; }

# check LABEL DETAIL COMMAND...: PASS when the command succeeds (its output is discarded).
check() {
  local label="$1" detail="$2"
  shift 2
  if "$@" >/dev/null 2>&1; then ok "$label"; else bad "$label" "$detail"; fi
}

# The kubectl arguments that act as a Lab identity; none for "admin" (you, admission alone).
as_args() {
  case "$1" in
    operator | reader | executor)
      printf '%s\n' "--as=system:serviceaccount:$ns:moks-lab-$1" "--as-group=system:serviceaccounts" \
        "--as-group=system:serviceaccounts:$ns" "--as-group=system:authenticated" ;;
    agent)
      printf '%s\n' "--as=system:serviceaccount:jithendar:seo-agent-manager" "--as-group=system:serviceaccounts" \
        "--as-group=system:serviceaccounts:jithendar" "--as-group=system:authenticated" ;;
    admin) ;;
    *) echo "unknown identity $1" >&2; exit 2 ;;
  esac
}

# refused_with RC OUTPUT TEXT: the request failed and its output names TEXT. admitted_with: it succeeded, with TEXT.
refused_with() { [[ "$1" -ne 0 && "$2" == *"$3"* ]]; }
admitted_with() { [[ "$1" -eq 0 && "$2" == *"$3"* ]]; }

echo "== Preconditions"
check "namespace $ns exists" "apply the lab group first" kubectl get namespace "$ns" -o name
for p in moks-lab-pods moks-lab-identities moks-lab-rbac moks-lab-rbac-subjects moks-lab-jithendar-pods; do
  check "admission policy $p is bound" "" kubectl get validatingadmissionpolicybinding "$p" -o name
done
# D-440: worker-4 is the Lab worker, chosen by its name and the GUI label; it is an ordinary worker with no Lab taint.
gui_nodes="$(kubectl get nodes -l moks.io/gui=true -o name)"
check "worker-4 carries moks.io/gui=true" "$gui_nodes" grep -Fqx 'node/worker-4' <<<"$gui_nodes"
check "no other node carries moks.io/gui=true" "$gui_nodes" test "$(grep -c . <<<"$gui_nodes" || true)" = 1
host="$(kubectl get node worker-4 -o jsonpath='{.metadata.labels.kubernetes\.io/hostname}' 2>/dev/null || true)"
check "worker-4's hostname label is worker-4" "got: ${host:-none}" test "$host" = worker-4
taints="$(kubectl get node worker-4 -o jsonpath='{range .spec.taints[*]}{.key}={.value}:{.effect}{"\n"}{end}' 2>/dev/null || true)"
check "worker-4 has no taint that would stop Lab pods" "$taints" test -z "$(grep -v '^node.kubernetes.io/' <<<"$taints" | grep -E ':(NoSchedule|NoExecute)$' || true)"

echo "== Grants (kubectl auth can-i)"
while IFS='|' read -r who want verb resource sub name where; do
  target="$resource${name:+/$name}"
  args=(auth can-i "$verb" "$target")
  [[ -z "$sub" ]] || args+=("--subresource=$sub")
  if [[ -n "$where" ]]; then args+=(-n "$where"); else args+=(-A); fi
  mapfile -t as < <(as_args "$who")
  got="$(kubectl "${args[@]}" "${as[@]}" 2>/dev/null || true)"
  expect=no; [[ "$want" == true ]] && expect=yes
  label="$who $verb $target${sub:+ ($sub)} in ${where:-all namespaces}: $expect"
  check "$label" "got: ${got:-error}" test "$got" = "$expect"
done < <(python3 "$here/lab-isolation-cases.py" can-i)

echo "== Admission (server dry-run)"
python3 "$here/lab-isolation-cases.py" render "$work/cases" > "$work/index"
while IFS='|' read -r section name who expect file; do
  mapfile -t as < <(as_args "$who")
  rc=0
  out="$(kubectl create --dry-run=server -f "$file" "${as[@]}" 2>&1)" || rc=$?
  case "$section" in
    allowed) check "allowed: $name (as $who)" "$out" test "$rc" -eq 0 ;;
    denied) check "denied: $name (as $who): $expect" "$out" refused_with "$rc" "$out" "$expect" ;;
    warned) check "warned: $name (as $who)" "$out" admitted_with "$rc" "$out" "$expect" ;;
  esac
done < "$work/index"

# Until Phase 20, seo-agent starts Lab Job pods in jithendar (moks-lab-jithendar-pods): its three templates as the Lab
# Manager pins them are admitted (with the injected sidecar); unpinned or privileged ones are refused.
echo "== Lab Job pods in jithendar (server dry-run)"
python3 - "$here/../kubernetes/seo-agent-40-seo-agent.yaml" "$work" > "$work/jithendar-index" <<'EOF'
import sys, yaml
docs = [d for d in yaml.safe_load_all(open(sys.argv[1], encoding="utf-8")) if isinstance(d, dict)]
data = next(d for d in docs if d["kind"] == "ConfigMap" and d["metadata"]["name"] == "seo-agent-lab-jobs")["data"]
def pod(template):
    tmpl = yaml.safe_load(data[template])["spec"]["template"]
    spec = tmpl["spec"]
    spec["nodeSelector"] = {"kubernetes.io/hostname": "worker-4", "moks.io/gui": "true"}
    spec["restartPolicy"] = "Never"
    meta = {"name": "lab-verify", "namespace": "jithendar", "labels": tmpl["metadata"]["labels"]}
    return {"apiVersion": "v1", "kind": "Pod", "metadata": meta, "spec": spec}
cases = [(f"allowed: {t} as the Lab Manager pins it", pod(t), "") for t in ("sandbox-job.yaml", "k3s-ro-job.yaml", "research-job.yaml")]
unpinned = pod("sandbox-job.yaml")
unpinned["spec"].pop("nodeSelector")
cases.append(("denied: a sandbox pod without the worker-4 selector", unpinned, "run on worker-4 only"))
privileged = pod("sandbox-job.yaml")
privileged["spec"]["containers"][0]["securityContext"]["privileged"] = True
cases.append(("denied: a privileged sandbox pod", privileged, "are not privileged"))
for i, (label, obj, expect) in enumerate(cases):
    path = f"{sys.argv[2]}/jithendar-{i}.yaml"
    with open(path, "w", encoding="utf-8") as f:
        f.write(yaml.safe_dump(obj, sort_keys=False))
    print(f"{label}|{expect}|{path}")
EOF
while IFS='|' read -r label expect file; do
  rc=0
  out="$(kubectl create --dry-run=server -f "$file" 2>&1)" || rc=$?
  if [[ -z "$expect" ]]; then
    check "$label" "$out" test "$rc" -eq 0
  else
    check "$label: $expect" "$out" refused_with "$rc" "$out" "$expect"
  fi
done < "$work/jithendar-index"

if [[ $live -eq 1 ]]; then
  echo "== Live: create, verify, delete (as the operator)"
  mapfile -t op < <(as_args operator)
  job="$work/cases/allowed-executor-job.yaml"
  svc="$work/cases/allowed-clusterip-service.yaml"
  if kubectl create -f "$job" "${op[@]}" >/dev/null; then
    ok "operator creates Job fixture"
    if kubectl -n "$ns" wait --for=condition=complete job/fixture --timeout=180s "${op[@]}" >/dev/null; then
      ok "Job fixture completes"
    else
      bad "Job fixture completes" "$(kubectl -n "$ns" get events --field-selector involvedObject.name=fixture -o name 2>&1 | head -5)"
    fi
    node="$(kubectl -n "$ns" get pods -l job-name=fixture -o jsonpath='{.items[0].spec.nodeName}' "${op[@]}")"
    check "its pod ran on worker-4" "node ${node:-none}" test "$node" = worker-4
    check "operator deletes Job fixture" "" kubectl -n "$ns" delete job fixture --wait=true "${op[@]}"
  else
    bad "operator creates Job fixture"
  fi
  if kubectl create -f "$svc" "${op[@]}" >/dev/null; then
    ok "operator creates ClusterIP Service fixture"
    type="$(kubectl -n "$ns" get service fixture -o jsonpath='{.spec.type}' "${op[@]}")"
    check "Service fixture is ClusterIP" "type $type" test "$type" = ClusterIP
    check "operator deletes Service fixture" "" kubectl -n "$ns" delete service fixture "${op[@]}"
  else
    bad "operator creates ClusterIP Service fixture"
  fi
  # Two GUI Jobs that each sleep: the second gets no pod while the first runs.
  for n in 1 2; do
    python3 - "$work/cases/allowed-gui-job.yaml" "$n" > "$work/gui-$n.yaml" <<'EOF'
import sys, yaml
job = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
job["metadata"]["name"] = f"fixture-gui-{sys.argv[2]}"
job["spec"]["template"]["spec"]["containers"][0]["command"] = ["sleep", "45"]
print(yaml.safe_dump(job, sort_keys=False))
EOF
    kubectl create -f "$work/gui-$n.yaml" "${op[@]}" >/dev/null || bad "operator creates GUI Job fixture-gui-$n"
    sleep 10
  done
  second="$(kubectl -n "$ns" get pods -l job-name=fixture-gui-2 -o name "${op[@]}")"
  events="$(kubectl -n "$ns" get events --field-selector involvedObject.name=fixture-gui-2 -o jsonpath='{range .items[*]}{.message}{"\n"}{end}' "${op[@]}")"
  if [[ -z "$second" && "$events" == *"exceeded quota"* ]]; then
    ok "a second GUI Job waits while one runs (exceeded quota)"
  else
    bad "a second GUI Job waits while one runs (exceeded quota)" "pods: ${second:-none}; events: $events"
  fi
  check "operator deletes the GUI Jobs" "" kubectl -n "$ns" delete job fixture-gui-1 fixture-gui-2 --wait=true "${op[@]}"
fi

echo "== $passed passed, $failed failed"
[[ $failed -eq 0 ]]
