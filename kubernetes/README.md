# jithendar.com manifests for the mk4 minikube cluster

Everything jithendar.com runs on the mk4 cluster, in one flat folder. Exported from the live cluster on 2026-10-29
with cluster-generated fields removed, not deployed by Argo CD. The file name says which group a manifest
belongs to; each group is applied on its own, and `scripts/manifests.sh <group>` prints it for `kubectl … -f -`.

| Group | Files | Applied by |
|---|---|---|
| `site` | `00-…` to `86-…`, listed in `kustomization.yaml` | CI (`deploy-kubernetes.yml`) on merge: all of it except the token Secrets and the ClusterRole/ClusterRoleBinding in `85-`, which `scripts/setup-ci-applier.sh` and `setup-ci-deployer.sh` apply |
| `seo-agent` | `seo-agent-*.yaml` (the SEO agent: its ConfigMap, the flow run pod's template, Deployment, Services, the NetworkPolicies of the agent and of run pods, and `seo-agent-60-dispatcher.yaml`: one CronJob that starts the flow schedules kept in the database every minute; the schedules are edited in Admin → CrewAI console → Schedules). Kong entities for `/mcp/*` are in `kong/seo-agent-mcp.deck.yaml` (decK, not kubectl) | kubectl apply -f -`), after `scripts/create-seo-agent-secrets.sh` and pgvector (moks-cms `services/www/docs/seo/MANUAL_SETUP.md` §13–15 and "v4"); then CI applies the application objects on merge (ConfigMap, Deployment, Services, NetworkPolicies) and rolls the agent when one of its ConfigMaps changed (annotation `jithendar.com/config-hash`). The CronJobs stay with a person |
| `flow-runs` | `flow-runs-*.yaml`: ServiceAccounts `flow-runner` and `seo-agent-manager`, and the agent's Role ("Flow runs in their own pods" below) | a person, never CI |
| `lab` | `lab-*.yaml`: the Lab's execution namespace `moks-lab` on the dedicated `linux-lab` worker, its reader, operator and executor identities, quotas, network rules and admission policies ("Lab isolation" below) | a person with cluster-admin, never CI |

## Site (`kustomization.yaml`)

| File | Resources |
|---|---|
| `00-namespace.yaml` | Namespace `jithendar` |
| `30-jithendar-com.yaml` | Deployment (no replica count: KEDA's, `35-autoscaling.yaml`), Service, Service `jithendar-com-internal` (SEO agent callbacks, port 9465, never routed publicly), PodDisruptionBudget, NetworkPolicy `jithendar-com`, NetworkPolicy `jithendar-com-cache-bus` (egress to the Valkey pods, pod port 6380 only) |
| `31-page-cache.yaml` | Deployment, Service and NetworkPolicy `page-cache`: the shared page cache, a small Valkey of the site's own (384 MB, nothing on disk, least used pages dropped; moks-cms D-329), and NetworkPolicy `jithendar-com-page-cache` (web and worker egress to it, port 6379) |
| `35-autoscaling.yaml` | KEDA ScaledObject `jithendar-com`: at least 2 pods, more on requests per second (Prometheus) or the web container's CPU; KEDA makes HPA `keda-hpa-jithendar-com` ("Autoscaling" below) |
| `60-istio-routing.yaml` | Delegate VirtualService `jithendar-com-site`: the default route of the jithendar.com routing table in the miniKube repo (`deploy/minikube/istio/edge`, which also does www → apex, HTTP → HTTPS and compression). Strips client trace headers |
| `70-observability.yaml` | Headless Service `jithendar-com-metrics` (Prometheus, port 9464) and Role/RoleBinding `alloy-logs`; see moks-cms `services/www/docs/OBSERVABILITY.md` |
| `80-ci-deployer.yaml` | ServiceAccount `github-ci-deployer`: CI may only set the image of, and restart, the site, the executor and the SEO agent (`scripts/setup-ci-deployer.sh`) |
| `85-ci-applier.yaml` | ServiceAccount `github-ci-applier`: `.github/workflows/deploy-kubernetes.yml` applies the site group, RBAC included, and may patch the Namespace `jithendar` (not Secrets, nothing else cluster-wide; read the file's header; `scripts/setup-ci-applier.sh`) |
| `86-ci-restarter.yaml` | ServiceAccount `github-ci-restarter`: moks-cms's release rolls the workloads in `jithendar` that run its images to the new digest with it (`kubectl set image`; list, watch, patch Deployments, StatefulSets and DaemonSets; read pods; nothing else). Applied, and its token written into moks-cms, by k8s-deployments → Contabo k3s CI access |

The site's Grafana dashboards are not here: they live in
[mrjithendar/monitoring](https://github.com/mrjithendar/monitoring) (`dashboards/private/Jithendar.com/`, signed-in only),
which deploys them.

## Python practice (moved)

The practice executor (code runner, namespace `jithendar`), its sandboxes, the problems and their manifests moved to
[`moks-tech/practice-programming`](https://github.com/moks-tech/practice-programming) on 2026-11-16; its CI deploys
the executor. Two things stay here: the site's egress rule to `app=practice-executor-api` (`30-jithendar-com.yaml`)
and the init container `practice-catalog`, which copies that repository's `practice-catalog:latest` into
`/app/practice` (`PRACTICE_CATALOG_PATH`). The CI deployer (`80-ci-deployer.yaml`) may still roll the two executor
Deployments: practice-programming's CI uses the same token.

## Database (shared CloudNativePG cluster)

The site's database is `jithendar` on the shared cluster `postgres-db/postgres-cluster` (miniKube repo,
`minikube-infrastructure/postgres.tf`, `postgres_databases.jithendar`). Terraform writes Secret
`jithendar/postgres-db-credentials`; the site reads its `uri` (PgBouncer pooler, session mode) as `DATABASE_URL`.
It was copied there from the old `jithendar-postgres` StatefulSet on 2026-11-09 (`dbMigration.sh` in the workspace,
row counts verified). The site's own Adminer (`/db`) and `db.jithendar.com` are gone with it: use the cluster's
`/postgres` UI and `postgres.jithendar.com` (miniKube repo, `deploy/minikube/postgres/access`).

## Autoscaling (KEDA)

KEDA (miniKube repo, `minikube-infrastructure/keda.tf`, namespace `keda`) sets how many site pods run: ScaledObject
`jithendar-com` in `35-autoscaling.yaml`, from which KEDA makes and updates HPA `keda-hpa-jithendar-com`. Never fewer
than 2 pods. More when the requests per second per pod (Prometheus, the public Service `jithendar-com` only) or the
`web` container's CPU (Metrics Server) pass their thresholds; the HPA follows whichever asks for more. Scaling down
waits 300 s (the HPA's default). `30-jithendar-com.yaml` has no `replicas`: a count there would be applied over
KEDA's on every deploy. CI applies the ScaledObject (Role `github-ci-applier`, `scripts/ci-app-manifests.py`).

**The owner's numbers.** `maxReplicaCount`, the Prometheus `threshold` (requests per second one pod should take) and
the CPU `value` (percent of the web container's 250m request) are `SET-ME` until chosen; `fallback` and a slower
scale-down are optional, commented out in the file. While any is `SET-ME`, the deploy leaves the ScaledObject out
(`scripts/ci-app-manifests.py`, a warning on the run names each value) and applies everything else, so releases and
deploys keep working and the site keeps the pods it has (2), without autoscaling. `scripts/tests/test_autoscaling.py`
skips the unset values and checks each one once it is set. Setting the last one turns autoscaling on at the next
deploy. What bounds `maxReplicaCount`:

- each pod requests 500m CPU and 1280Mi memory since the SEO agent became its second container (D-105; `web` 250m /
  512Mi, `seo-agent` 250m / 768Mi; limits 2 CPU / 1536Mi and 1 CPU / 1280Mi), and the topology spread
  (`DoNotSchedule`, one skew across the three workers) puts the third pod on whichever worker has none: that worker
  must have the room;
- each pod opens database connections through PgBouncer in session mode (20 server connections per pooler pod, two
  pods; role `jithendar` limited to 50): `web` up to `DATABASE_POOL_MAX` (5), and its `seo-agent` up to 6 (async pool)
  + 2 (CrewAI persistence) + 1 per flow run in progress (its advisory lock), 2 of them held even when idle. So 8 pods
  can ask for more than 100, against 40 server connections: past that, requests queue for a connection. Not changed
  here (no numbers are preset): lower `maxReplicaCount`, the pools, or raise the pooler's size, as the owner decides.

**Once, before the first deploy without `replicas`.** `kubectl apply` (client-side) remembers the last applied
manifest in an annotation. Applying one without `replicas` when the annotation still has `replicas: 2` deletes the
field, and the Deployment drops to 1 pod until KEDA's HPA brings it back to 2. Rewrite the annotation from the new
manifest first, right before merging; if another deploy runs in between, do it again. Done on mk4 on 2026-11-26 (the
annotation has no `replicas`), so only needed again if a manifest with `replicas` is applied:

```sh
scripts/manifests.sh site | python3 -c 'import sys, yaml; print(yaml.safe_dump(next(d for d in yaml.safe_load_all(sys.stdin) if d and d["kind"] == "Deployment" and d["metadata"]["name"] == "jithendar-com")))' > /tmp/jithendar-com-deployment.yaml
kubectl -n jithendar apply set-last-applied -f /tmp/jithendar-com-deployment.yaml
kubectl -n jithendar get deployment jithendar-com -o jsonpath='{.metadata.annotations.kubectl\.kubernetes\.io/last-applied-configuration}' | python3 -c 'import json, sys; print("replicas" in json.load(sys.stdin)["spec"])'   # False
```

**Checking it**

```sh
kubectl -n jithendar get scaledobject jithendar-com        # READY True; ACTIVE True while a trigger is above its threshold
kubectl -n jithendar get hpa keda-hpa-jithendar-com        # both metrics with current values, MINPODS 2
kubectl -n jithendar describe scaledobject jithendar-com   # conditions and events (a Prometheus error shows here)
kubectl -n keda logs deploy/keda-operator -c keda-operator --tail=50
```

`READY False` with a Prometheus error: KEDA's operator could not query `prometheus.monitoring` (its sidecar, or
monitoring's AuthorizationPolicy in the miniKube repo). Pods `Pending` after a scale-up: no worker has the room the
topology spread allows.

## The lab's throwaway Kubernetes clusters (moks-cms D-302, D-325, KAN-130)

A lab run that asks for a cluster (`cluster="vcluster"` on a sandbox block, or `lab:cluster=vcluster` in the command)
gets one vCluster of its own (v0.38.0, "k8s" distro: a real API server and controller manager in one unprivileged
pod), made by `seo-agent` before the run's Job and deleted after the run. The lab pod gets its kubeconfig (KUBECONFIG
is set) and is cluster-admin there only. Owner 2026-12-14: in lab namespaces of their own, so the rights a vCluster
needs (Secrets, pods, exec in its namespace) reach nothing of the site's. vCluster allows one cluster per namespace, so
there is one slot namespace per run slot, `moks-lab-1`..`moks-lab-4` (D-325): a run takes a free slot (no `lab-vc-*`
Service or Deployment and no running pod in it) or waits for one within `SEO_LAB_START_TIMEOUT_SECONDS`, else it is
"not verified". The old single namespace `moks-lab` (D-302) is unused; delete it by hand.

| What | Manifest | Applied by |
|---|---|---|
| Namespaces `moks-lab-1`..`moks-lab-4`, each with ServiceAccounts `lab-vcluster` (control planes, the chart's own Role) and `lab-vcluster-workload` (no rights); Role `seo-agent-vcluster` for `jithendar/seo-agent-manager` (services, secrets, deployments: create, get, list, delete; pods: get, list); ResourceQuota and LimitRange; NetworkPolicies | `flow-runs-20-moks-lab.yaml` | k8s-deployments → "Contabo k3s CI access" (`contabo-k3s/ci-access.yml`) |
| The template each cluster is made from (ConfigMap `seo-agent-lab-vcluster`): the chart rendered by `scripts/lab-vcluster/render.sh` from `scripts/lab-vcluster/values.yaml` | `seo-agent-42-lab-vcluster.yaml` | CI (seo-agent group) |
| `SEO_LAB_VCLUSTER_TEMPLATE`, `SEO_LAB_VCLUSTER_NAMESPACES`; the sandbox pods' egress to a control plane (port 8443) in every slot | `seo-agent-40-seo-agent.yaml` | CI |

The agent makes the run's Service first and the config Secret and Deployment owned by it; vCluster owns everything it
makes (certificates, its kubeconfig Secret `vc-<name>`, synced pods and Services) by the same Service. Deleting the
Service deletes the cluster, and the agent's leftover sweep finds clusters of a pod that is gone by their Service.

Limits (no number chosen here; scripts/tests/test_lab_vcluster.py keeps them in step): each control plane gets the
default run size as limits (1 CPU / 512Mi; measured 363 MB idle and 370 MB with three pods on 2026-12-14), every
container without its own gets the same by LimitRange, none more than the large size (2 CPU / 2Gi), and each slot
namespace at most one large run's worth (2 CPU / 2Gi limits; 4 slots = 8 CPU / 8Gi as before). A run with a cluster
takes the large size and a run slot, so at most 4 clusters exist at once. **Owner, not set:** caps on the number of
pods, Services and PersistentVolumeClaims and on `requests.storage` per slot.

Images (all `ghcr.io/mrjithendar/lab-emulators`, pinned by digest, amd64 + arm64, copied by moks-cms "Mirror lab
emulator images"): `vcluster-oss-0.38.0`, `vcluster-kubernetes-v1.36.6`, `coredns-1.14.2`, `alpine-3.20`.

```bash
for n in 1 2 3 4; do kubectl -n moks-lab-$n get deploy,svc,pods; done   # clusters of runs in progress (lab-vc-<run id>)
kubectl get resourcequota -A | grep lab-vclusters
```

## Lab isolation on the dedicated linux-lab worker (moks-cms D-405, KAN-191)

Phase 18 of the Lab consolidation (Jira epic KAN-188). The Lab is to run as Kubernetes Jobs on one K3s worker, the
GNOME desktop VPS joined as `linux-lab` with the labels `moks.io/workload=lab`, `moks.io/gui=true`,
`moks.io/platform=linux` and the taint `moks.io/dedicated=lab:NoSchedule` (k8s-deployments
`contabo-k3s/ansible/vars/linux-lab-worker.yml`). These manifests are the controls that must hold before Phase 20
(KAN-193) sends any Lab Job there. Nothing changes for today's Lab Jobs, which seo-agent still starts in `jithendar`
with the templates in `seo-agent-40-seo-agent.yaml`, or for the vCluster slots `moks-lab-1`..`moks-lab-4`.

| File | What |
|---|---|
| `lab-10-moks-lab.yaml` | Namespace `moks-lab` (Pod Security `restricted`, not meshed); PriorityClasses `moks-lab-batch` and `moks-lab-gui` (never preempt); ServiceAccounts `moks-lab-executor`, `moks-lab-reader`, `moks-lab-operator` and `default`, none mounting a token; ClusterRole/Binding `moks-lab-reader`; Role/RoleBinding `moks-lab-operator`; Role/RoleBinding `moks-lab-token-requester` (seo-agent); ResourceQuotas `moks-lab` and `moks-lab-gui`; LimitRange `moks-lab` |
| `lab-20-network.yaml` | NetworkPolicies: deny everything in and out, then DNS, seo-agent's callback and the tool cache for executors, the callback and the API server for readers |
| `lab-30-admission.yaml` | ValidatingAdmissionPolicies `moks-lab-pods`, `moks-lab-identities`, `moks-lab-rbac`, `moks-lab-rbac-subjects` (Deny) and `moks-lab-placement` (Warn and Audit until the DaemonSet review) |

**Identities.**

| Identity | May | May not |
|---|---|---|
| `moks-lab-reader` | get and list an allowlist of kinds cluster-wide: the k3s-ro runner's (`seo-lab-k3s-ro`, unchanged) plus priority and runtime classes, endpoint slices, events and metrics | Secrets, ConfigMaps, ServiceAccounts, `pods/log`, any subresource, anything that writes; KEDA TriggerAuthentications, the CNPG Barman ObjectStore and k3s HelmChart values |
| `moks-lab-operator` | create, read and delete Jobs, Deployments and ClusterIP Services in `moks-lab`; read pods, their logs and events there | bare pods, Secrets, ConfigMaps, ServiceAccounts, tokens, exec, attach, port-forward, RBAC, any other namespace |
| `moks-lab-executor` | nothing (no binding, no token) | everything |
| `jithendar/seo-agent-manager` | request a short-lived token for `moks-lab-operator` or `moks-lab-reader` only | any other right in `moks-lab` |

**No Secret or ConfigMap for a Lab identity, by any path.**

| Path | What stops it |
|---|---|
| get, list or watch a Secret or ConfigMap | RBAC: no Role grants it (admission never sees reads); `scripts/tests/test_lab_isolation.py` checks every binding in this repository that names a Lab identity |
| create, change or delete one | RBAC, and `moks-lab-identities` |
| a pod in `moks-lab` that mounts one (`secret`, `configMap`, `projected`, CSI) or reads one into its environment (`envFrom`, `secretKeyRef`, `configMapKeyRef`) | `moks-lab-pods`: only `emptyDir` and `downwardAPI` volumes; the reader's own token volume is the one exception |
| a pod that runs as another ServiceAccount, or mounts a token | `moks-lab-pods`: executor pods run as `moks-lab-executor` with `automountServiceAccountToken: false`, reader pods as `moks-lab-reader` |
| exec, attach, port-forward or an ephemeral container into a pod that holds one (production's included) | RBAC, and `moks-lab-identities` in every namespace (CONNECT) |
| a token request for a ServiceAccount that can read one | RBAC, and `moks-lab-identities` |
| impersonation | RBAC: no Lab identity has the `impersonate` verb (admission cannot see it) |
| a Secret placed in `moks-lab` for a pod to find | ResourceQuota `moks-lab`: `secrets: "0"`, and `configmaps: "1"` (the cluster's `kube-root-ca.crt`) |
| an RBAC change that grants one | `moks-lab-identities` (no RBAC writes by Lab identities), `moks-lab-rbac` (only the two reviewed Roles and RoleBindings in `moks-lab`), `moks-lab-rbac-subjects` (only the two reviewed bindings may name a Lab identity) |

Not covered by admission, so checked by hand after the apply: a binding to a group that contains every
ServiceAccount (`system:serviceaccounts`, `system:authenticated`) that grants reads of Secrets or ConfigMaps.
`kubectl auth can-i --list --as=system:serviceaccount:moks-lab:moks-lab-executor -n jithendar` must show none.

**Admission (`moks-lab-pods`), besides the above.** In `moks-lab`: Pods, Jobs and Deployments only; no privileged
containers, privilege escalation, added capabilities, host network, PID, IPC or ports, `hostPath` (the container
runtime's socket included), Unconfined seccomp or AppArmor, sysctls, image pull Secrets, ephemeral containers or
runtime class; non-root; a `moks.io/lab-role` of `executor` or `reader`; `nodeSelector` with `moks.io/workload: lab`
and `moks.io/platform: linux` (GUI pods also `moks.io/gui: "true"`); a toleration of `moks.io/dedicated=lab:NoSchedule`
and of nothing else but the default `not-ready` and `unreachable`; no `nodeName`; PriorityClass `moks-lab-gui` for GUI
pods (label `moks.io/gui: "true"`), `moks-lab-batch` for the rest; CPU and memory limits. Placement elsewhere:
`moks-lab-placement` flags any pod or workload outside `moks-lab` that tolerates the lab taint, by its key or by a
wildcard toleration, unless it is a reviewed DaemonSet.

**Network.** Every pod in `moks-lab` is denied all traffic in and out. Executors may reach DNS, `seo-agent:8080` (the
callback) and `lab-tool-cache:8080` in `jithendar`; readers DNS, the callback and the API server (the same address as
`seo-lab-k3s-ro-kube-api`, kept in step by the test). No internet, database, node address or other run.

**Quotas and the one GUI job.** ResourceQuota `moks-lab` caps all Lab pods together at 2 CPU / 2Gi (requests and
limits), 6Gi of ephemeral storage, 3 pods, 6 Jobs, 2 Deployments, 2 Services, and no claims, NodePorts or load
balancers; LimitRange `moks-lab` gives a container without its own the default run size (1 CPU / 512Mi, requests
100m / 128Mi) and admits none above the large size (2 CPU / 2Gi). ResourceQuota `moks-lab-gui` admits one pod of
PriorityClass `moks-lab-gui`, so a second GUI Job gets no pod ("exceeded quota") until the first ends. The numbers are
provisional (capacity below).

### DaemonSets and tolerations on linux-lab (review)

Anything that tolerates every taint, or the lab taint, lands on `linux-lab` beside the owner's desktop. What the
repositories show (to be confirmed on the cluster with the commands below before `moks-lab-placement` denies):

| Workload | Toleration | On linux-lab? | Status |
|---|---|---|---|
| `binfmt/binfmt` (DaemonSet, k8s-deployments `deploy/minikube/binfmt`) | `operator: Exists` (every taint) | Yes. Its privileged init container registers qemu with the host kernel once (binfmt_misc is host-wide, the desktop included); the Lab's qemu failover layer needs it on the node where Lab Jobs run (moks-cms D-264) | Provisionally reviewed, in `moks-lab-placement`. Owner: keep it there, or exclude the node and drop qemu failover on linux-lab |
| `istio-system/istio-cni-node` (DaemonSet, istio `cni` chart) | the chart's defaults tolerate every NoSchedule and NoExecute taint | Yes. Chains Istio's CNI plugin into the node's CNI config through `hostPath`; `moks-lab` is not meshed, so Lab pods do not need it | Provisionally reviewed, in `moks-lab-placement`. Owner: keep it, or exclude the node in `deploy/minikube/istio/cni.yaml` (affinity on `moks.io/workload NotIn [lab]`) |
| k3s `svclb-*` (ServiceLB DaemonSets) | control-plane and `CriticalAddonsOnly` only | No | Nothing to do |
| local-path-provisioner helper pods | `node.kubernetes.io/disk-pressure` only | Only for a volume on that node; `moks-lab` has no claims | Nothing to do |
| system-upgrade-controller plan Jobs | as each Plan sets | Only if a Plan selects the node; `linux-lab` is upgraded by "Linux Lab Worker Management" (`lab_action: upgrade`) | Plans should select `moks.io/workload notin (lab)` |
| A pod created with `spec.nodeName` (no scheduler, so no taint check), e.g. `kubectl debug node/...` | any | Only if aimed at the node | Not matched by admission (it cannot read the node's labels); an admin action, listed here |

```bash
# Everything that tolerates every taint or the lab taint, cluster-wide (DaemonSets, Deployments, StatefulSets, Jobs):
kubectl get ds,deploy,sts,job -A -o json | python3 -c 'import json,sys
for i in json.load(sys.stdin)["items"]:
    t = i["spec"]["template"]["spec"].get("tolerations") or []
    if any(x.get("key") == "moks.io/dedicated" or (not x.get("key") and x.get("operator") == "Exists") for x in t):
        print(i["kind"], i["metadata"]["namespace"] + "/" + i["metadata"]["name"])'
# What runs on the lab node now, and what moks-lab-placement has flagged since it was applied:
kubectl get pods -A --field-selector spec.nodeName="$(kubectl get nodes -l moks.io/workload=lab -o jsonpath='{.items[0].metadata.name}')"
kubectl get --raw /metrics | grep 'apiserver_validating_admission_policy_check_total.*moks-lab-placement'
```

After the review: put the accepted `namespace/name` pairs in `moks-lab-placement`'s `reviewed` variable and in this
table, change its binding to `["Deny"]`, apply again.

### Capacity with a personal RDP session active (to measure)

Provisional numbers: `linux-lab` has 6 CPUs and 11.7 GiB. The worker's kubelet reserves `system-reserved` 3.5 CPU / 8Gi
for the desktop, `kube-reserved` 250m / 512Mi and evicts below 500Mi free, which leaves about 2.25 CPU and 2.7 GiB
allocatable, less the reviewed DaemonSets (`istio-cni-node` and `binfmt`'s sleeper, about 0.1 CPU and 0.1 GiB). The
quota (2 CPU / 2Gi) fits inside that. To measure once the node is joined, with the owner's RDP session open and in
use, and change `lab_kubelet_args` (k8s-deployments) and ResourceQuota `moks-lab` here from the results:

| Measurement | How | Result |
|---|---|---|
| Desktop and system use, idle and in use, RDP active | `systemd-cgtop -n 3 -d 10` and `free -m` on the host over 15 minutes; peak of `user.slice` + `system.slice` | not measured |
| Node allocatable after the join | `kubectl describe node <lab node>` (Allocatable, Allocated resources) | not measured |
| One default sandbox Job, one large Job, one GUI Job, each while RDP is active | the run's CPU and memory peak (`kubectl top pod -n moks-lab`), the desktop's responsiveness (input delay noted by the owner), any eviction (`kubectl get events -n moks-lab`) | not measured |
| GUI job concurrency | `scripts/lab-isolation-verify.sh --live`: the second GUI Job waits | not measured |
| Disk | `df -h /var/lib/rancher` before and after a day of runs (eviction is at 10% free) | not measured |

### Apply, verify, roll back

Nothing here is applied by CI or has been applied yet. With cluster-admin, after the owner's approval:

```bash
kubectl get namespace moks-lab && kubectl -n moks-lab get all,roles,rolebindings,secrets,configmaps   # D-302 leftovers?
kubectl delete namespace moks-lab        # only if the old D-302 namespace is still there (owner's yes): nothing of it may survive
scripts/manifests.sh lab | kubectl diff -f -
scripts/manifests.sh lab | kubectl apply -f -
KUBE_CONTEXT=<context> scripts/lab-isolation-verify.sh            # grants and server dry-runs of every case, read-only
KUBE_CONTEXT=<context> scripts/lab-isolation-verify.sh --live     # once linux-lab is joined: a real Job, Service and GUI pair
```

Roll back, in this order of severity: pause the Lab by deleting its Jobs (`kubectl -n moks-lab delete jobs --all`);
revoke the operator (`kubectl -n moks-lab delete rolebinding moks-lab-operator moks-lab-token-requester`); if a policy
gets in the way, set its binding back to `["Warn", "Audit"]` rather than delete it; `scripts/manifests.sh lab |
kubectl delete -f -` removes everything, the namespace included. The worker stays tainted and isolated throughout
(k8s-deployments "Linux Lab Worker Management": cordon, drain, leave).

### What Phase 20 (KAN-193) must change in seo-agent

`scripts/tests/test_lab_isolation.py` (class `Phase20`) shows the templates admitted with exactly these changes:

- Start Lab Jobs in `moks-lab`, acting as `moks-lab-operator` with a token from the TokenRequest API
  (`serviceaccounts/moks-lab-operator/token`, short expiry), not as `seo-agent-manager`'s own token.
- Every Lab pod template: label `moks.io/lab-role: executor` (or `reader` for k3s-ro), ServiceAccount
  `moks-lab-executor` (`moks-lab-reader`), `priorityClassName: moks-lab-batch`, the three `moks.io/` node labels as
  `nodeSelector`, the toleration `moks.io/dedicated=lab:NoSchedule`; GUI runs also `moks.io/gui: "true"` and
  `moks-lab-gui`, queued by the Lab Manager one at a time.
- The research template reads its LiteLLM key from Secret `seo-lab-research` through `secretKeyRef`, which `moks-lab`
  refuses: deliver the key another way (for example in the run's request from seo-agent) or keep research runs off the
  Lab node.
- The BuildKit sidecar (seccomp and AppArmor `Unconfined`) is refused in `moks-lab`: image builds need a rootless
  builder that runs under RuntimeDefault, or stay unsupported on `linux-lab`.
- `LAB_CALLBACK_TOKEN` and `LAB_KUBECONFIG` are plain environment values in the Job spec (finding F7), which the reader
  can read in pod specs: move them out of the spec, or have seo-agent's sanitiser drop pod environments.
- The callback: seo-agent's NetworkPolicy must admit `moks-lab` executors and readers on 8080, and its STRICT mTLS a
  plain-text callback from the unmeshed namespace (a port-level PeerAuthentication exception), or the callback goes
  through another path.
- Pool emulators, the browser proxy and vCluster slots are not reachable from `moks-lab` yet; each recipe that needs
  one adds a reviewed egress rule in `lab-20-network.yaml` (Phase 21).

## Flow runs in their own pods (D-114)

How it works: moks-cms `docs/seo/EXECUTION.md`. Here everything is in namespace `jithendar`:

| What | Manifest |
|---|---|
| `jithendar-com`: pages only (`WEB_ROLE=web`), KEDA scales it | `30-jithendar-com.yaml` |
| `jithendar-com-worker`: background work and the agent's callbacks, 1 replica | `30-jithendar-com.yaml` |
| `seo-agent`: the agent service and execution manager, image `moks-cms-runner` | `seo-agent-40-seo-agent.yaml` |
| The run pod's template (ConfigMap `seo-agent-flow-job`) and its network rules | `seo-agent-40-seo-agent.yaml` |
| The run pods' and the agent's ServiceAccounts, and the agent's right to make Jobs | `flow-runs-10-access.yaml` |

This replaces the agent as a container of every site pod (D-105). Every flow run is one Job; the pod is removed about
30 s after it ends. Logs stay in Loki and on the admin run page. A run pod reads only the keys it needs from the
namespace's Secrets, as files, when it starts.

**What sharing the namespace means.** Kubernetes cannot limit "may create Jobs" to some Jobs: if the agent service were
taken over, it could start a pod that mounts any Secret here (the site's included) or runs as any ServiceAccount here,
and could delete other Jobs. Run pods themselves have no Kubernetes rights. There is also no quota on flow pods (a quota
or LimitRange here would count the site too): the ceiling is **Flow pods at once**, which runs started by other runs do
not wait for.

```bash
kubectl -n jithendar get pods -l app=flow-run      # what is running now
kubectl -n jithendar logs deploy/seo-agent -f      # the manager: "Asked Kubernetes for a pod", "flow pod removed"
kubectl -n jithendar exec deploy/seo-agent -c seo-agent -- python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8080/readyz').read().decode())"
```

### Switch-over, once, in this order

The deploy refuses, changing nothing, while an image cannot be pulled or one of the two ServiceAccounts is missing
(`scripts/preflight-deploy.py`). It cannot see the rest: without the moks-rag change (step 2) run pods and Ask the Blog
cannot reach the embeddings model.

1. moks-cms released with D-114: both `ghcr.io/mrjithendar/moks-cms:latest` and `moks-cms-runner:latest` exist, and the
   new `moks-cms-runner` package is **public** (the release job says so if it is not).
2. Merged and live: moks-rag (bge-m3 admits the run pods and the agent) and practice-programming (the executor admits
   the worker).
3. A person creates the ServiceAccounts and the agent's rights (CI cannot):
   ```bash
   scripts/manifests.sh flow-runs | kubectl apply -f -
   ```
4. When no flow run is in progress (AI & SEO → Runs), merge this pull request. The deploy creates the worker, moves the
   agent to its own Deployment and restarts the site without the agent container.
5. A person applies the dispatcher CronJob (CI never applies CronJobs):
   `kubectl apply -f kubernetes/seo-agent-60-dispatcher.yaml`
6. Set **AI & SEO → Settings → Agent limits → Flow pods at once** (0 = no limit).
7. Check: `/readyz` above says `"execution": "kubernetes"` with no notes; run a flow from the console and see its pod
   appear and disappear; a scheduled publish happens; Prometheus `up{job="seo-agent"}` and `up{job="jithendar-com"}`.

Back to the agent inside the site's processes: set `FLOW_EXECUTION: local` in `seo-agent-config`. To return to one
Deployment, revert this change (runs that have pods finish first).

## Traefik (gone)

Traefik was uninstalled on 2026-11-09; the Istio gateway in the miniKube repo (`deploy/minikube/istio`) is the only
edge, with its own wildcard certificate (DNS-01). The old HTTP-01 ClusterIssuers `letsencrypt-prod`/`-staging`, the
Certificates `jithendar-com` and `db-jithendar-com`, Traefik's TLSStore, IngressRouteTCP, TLSOption and MiddlewareTCP
were deleted from mk4 the same day, and nothing here admits the `traefik` namespace any more. The namespace is STRICT
mTLS with no plain-text port: Prometheus scrapes `:9464` over mTLS through its own sidecar.

## Before the first deploy

These Secrets must exist in `jithendar`; they are never committed. `KUBE_CONTEXT=mk4 scripts/create-secrets.sh`
creates `jithendar-com-env`; Terraform in the miniKube repository writes the database and Redis ones.

- `jithendar-com-env` (site configuration)
- `postgres-db-credentials` (key `uri`, read as `DATABASE_URL`): the shared CloudNativePG cluster in namespace
  `postgres-db`, written by Terraform in the miniKube repository (`minikube-infrastructure/postgres.tf`)
- `redis-practice-credentials` (key `uri`, read as `EXECUTOR_REDIS_URL` by the practice executor): the shared Valkey
  in namespace `redis`, written by Terraform in the miniKube repository (`minikube-infrastructure/redis.tf`,
  `redis_tenants.practice`). The site itself has no `REDIS_URL` (removed 2026-11-09)
- `redis-site-cachebus-credentials` (key `uri`, read as `CACHE_BUS_REDIS_URL` by the site, through an explicit `env`
  entry, never `envFrom`): the site's cache bus, PUBLISH/SUBSCRIBE only on the shared Valkey (ACL user `site-cachebus`,
  `redis_tenants.site-cachebus`). Optional: the site starts without it and keeps TTL-only caches. Apply order:
  1. miniKube repo: add the tenant (moks-cms `services/www/docs/redis-site-cachebus.md`), `terraform apply`;
  2. check the Secret appeared: `kubectl -n jithendar get secret redis-site-cachebus-credentials`;
  3. run the `deploy to kubernetes` workflow by hand (or
     `kubectl -n jithendar rollout restart deployment/jithendar-com`: env is read at pod start);
  4. the ACL check in that document, then Admin → System status shows "cache bus: connected".

No pull secret: every image the site, the practice executor and the sandbox pods run is public on `ghcr.io/mrjithendar`.

## Deploy

The site runs one image of its own, `ghcr.io/mrjithendar/moks-cms:latest`, the CMS named in
`30-jithendar-com.yaml`. moks-cms's CI builds it, and it serves any site. Articles live in Postgres and `/images/…`
in R2: `.github/workflows/content.yml` pushes them through the site's API, with no image and no restart. `site.json`
and `config/` are ConfigMap `jithendar-com-site`, generated by `kustomization.yaml` and mounted at `/app/site`; a
change to them is applied, and rolls the site, like any manifest. The manifests name `moks-cms:latest` and
`moks-cms-runner:latest`; moks-cms rolls them out itself after each release (its job `rollout`, as
`github-ci-restarter`, `86-ci-restarter.yaml`): `kubectl set image` to the new digest, only where those images run,
web app first.

Manifest changes are applied by `.github/workflows/deploy-kubernetes.yml` when their pull request is merged. It is a
rolling update of what changed, never a restart (owner, 2026-12-05). Before the diff, `scripts/rolling-update.py
prepare` rewrites both moks-cms images to the digest `:latest` points to now (the same lookup the release makes), and
gives every workload a hash of the ConfigMaps its pods read (annotation `jithendar.com/config-hash`). So the apply
changes a pod template only when a release has moved `:latest`, a manifest changed, or a ConfigMap the pods read
changed, and Kubernetes replaces only those pods, one at a time. `scripts/rolling-update.py apply` applies the `site`
group, waits for the rollouts it started, then does the same for `seo-agent` (the web app applies the migrations the
SEO agent needs). Workloads it does not apply (the practice executor) are never touched. Until 2026-12-05 every deploy
re-applied `:latest`, which undid the release's digest pin, and restarted all five workloads in the namespace. To
re-apply everything without a merge (it rolls only what differs from the cluster), which is what `./deploy.sh` did
until it was removed on 2026-11-14:

```sh
gh workflow run deploy-kubernetes.yml --ref master     # or Actions → deploy to kubernetes → Run workflow
```

By hand, with the `mk4` kubeconfig, the same objects are `kubectl apply -k kubernetes`.

**Kube context.** Every script that changes the cluster (`scripts/create-*`, `set-*`, `setup-ci-*`) sources `scripts/lib/kube-context.sh`: it targets `KUBE_CONTEXT` if set, otherwise the
current kubectl context, refuses a context that doesn't exist, prints the context and its API server, and passes
`--context` to every kubectl call so the whole run stays on one cluster. Without `KUBE_CONTEXT` it asks for confirmation
when run from a terminal (`YES=1` skips the question; CI and pipes never prompt). `scripts/manifests.sh` only prints,
so it has no guard; the `kubectl` you pipe it into uses your current context.
Tests: `bash scripts/tests/kube-context.test.sh` and `python3 -m unittest discover -s scripts/tests -p 'test_*.py'`
(stub kubectl, no cluster).

Server dry-runs, applies the `site` group, waits for the rollouts of what changed and runs `scripts/smoke.sh`.

To apply manifest changes without a new image, review and apply one group directly:

```sh
scripts/manifests.sh site | kubectl diff -f -
scripts/manifests.sh site | kubectl apply -f -
```

(`kubectl apply -k kubernetes` is the same as the `site` group.) Never `kubectl apply -f kubernetes/`: it would apply
every group at once and try to apply `kustomization.yaml` itself.

A pull request merged into `master` that changes `kubernetes/` also runs `.github/workflows/deploy-kubernetes.yml`, which applies the
application objects of the site and seo-agent groups as `github-ci-applier` (never `flow-runs` or `lab`) (moks-cms `services/www/docs/DEPLOYMENT.md`).
