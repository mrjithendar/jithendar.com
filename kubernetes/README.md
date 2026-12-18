# jithendar.com manifests for the mk4 minikube cluster

Everything jithendar.com runs on the mk4 cluster, in one flat folder. Exported from the live cluster on 2026-10-29
with cluster-generated fields removed, not deployed by Argo CD. The file name says which group a manifest
belongs to; each group is applied on its own, and `scripts/manifests.sh <group>` prints it for `kubectl … -f -`.

| Group | Files | Applied by |
|---|---|---|
| `site` | `00-…` to `86-…`, listed in `kustomization.yaml` | CI (`deploy-kubernetes.yml`) on merge: all of it except the token Secrets and the ClusterRole/ClusterRoleBinding in `85-`, which `scripts/setup-ci-applier.sh` and `setup-ci-deployer.sh` apply |
| `seo-agent` | `seo-agent-*.yaml` (the SEO agent: its ConfigMap, the flow run pod's template, Deployment, Services, the NetworkPolicies of the agent and of run pods, and `seo-agent-60-dispatcher.yaml`: one CronJob that starts the flow schedules kept in the database every minute; the schedules are edited in Admin → CrewAI console → Schedules). Kong entities for `/mcp/*` are in `kong/seo-agent-mcp.deck.yaml` (decK, not kubectl) | kubectl apply -f -`), after `scripts/create-seo-agent-secrets.sh` and pgvector (moks-cms `services/www/docs/seo/MANUAL_SETUP.md` §13–15 and "v4"); then CI applies the application objects on merge (ConfigMap, Deployment, Services, NetworkPolicies) and rolls the agent when one of its ConfigMaps changed (annotation `jithendar.com/config-hash`). The CronJobs stay with a person |
| `flow-runs` | `flow-runs-*.yaml`: ServiceAccounts `flow-runner` and `seo-agent-manager`, and the agent's Role ("Flow runs in their own pods" below) | a person, never CI |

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

## The Lab pods (retired 2026-12-18, moks-cms D-444)

The owner made the Ubuntu desktop on `worker-4` the only Lab (KAN-188, 2026-12-18): "I wanted to make gui is the only
lab no other pods should needed". So no Lab pod runs in the cluster any more:

- `seo-agent-40-seo-agent.yaml` sets `SEO_LAB_DISPATCH_PAUSED=1` (the agent creates no Lab Job; a run that asks for one
  is refused as "paused"), `SEO_LAB_VERIFICATION_ENABLED=false` (the article flow runs no Lab code check and says so on
  the draft) and `SEO_LAB_RESEARCH_CREW=false`, and no longer sets the tool cache, the emulator pool or the vCluster
  slots. Since the second change of 2026-12-18 it has no Lab Job templates either, so the agent's Lab Manager is not
  configured and every Lab endpoint answers "not configured"; the three switches stay off as a second guard.
- The Lab Job templates (ConfigMap `seo-agent-lab-jobs`, its mount and the agent's `POD_IP`), the Lab pods'
  NetworkPolicies (`seo-lab-sandbox`, `seo-lab-research`, `seo-lab-k3s-ro`, `seo-lab-k3s-ro-kube-api`), their place in
  NetworkPolicy `istio-sidecars`, the agent's way to Docling (only Lab research used it) and the read-only account
  `seo-lab-k3s-ro` (ServiceAccount, ClusterRole, ClusterRoleBinding in `flow-runs-10-access.yaml`) are gone too, so
  no deploy brings them back.
- The manifests of the tool cache (`seo-agent-45-lab-tool-cache.yaml`), the emulator pool and its browser image keeper
  (`seo-agent-55-lab-pool.yaml`), the vCluster template (`seo-agent-42-lab-vcluster.yaml`), the vCluster slot namespaces
  (`flow-runs-20-moks-lab.yaml`) and the never-applied Lab isolation group (`lab-*.yaml`, D-405) are gone from this
  repository, with their tests and `scripts/lab-isolation-verify.sh`.

CI never deletes anything (no `--prune`), so the objects already on the cluster stay until a person deletes them. With
cluster-admin, **after** the deploy of this change has rolled `seo-agent` (its pod no longer mounts
`seo-agent-lab-vcluster`), from a checkout of this repository:

```bash
kubectl -n jithendar rollout status deploy/seo-agent        # the new agent pod is up first
B=dea3d13                                                    # the last commit that still had the Lab manifests
for f in seo-agent-55-lab-pool.yaml seo-agent-45-lab-tool-cache.yaml seo-agent-42-lab-vcluster.yaml \
         flow-runs-20-moks-lab.yaml lab-30-admission.yaml lab-20-network.yaml lab-10-moks-lab.yaml; do
  git show "$B:kubernetes/$f" | kubectl delete --ignore-not-found -f -
done
kubectl delete --ignore-not-found validatingadmissionpolicybinding moks-lab-placement
kubectl delete --ignore-not-found validatingadmissionpolicy moks-lab-placement
kubectl delete --ignore-not-found namespace moks-lab        # the old D-302 namespace, if it is still there
kubectl -n jithendar get deploy,ds,scaledobject,pvc,cm | grep -E 'lab-pool|lab-tool-cache|lab-vcluster'   # expect nothing
kubectl get ns | grep moks-lab                              # expect nothing
```

This removes the tool cache's volume (`lab-tool-cache`, 10Gi of cached Lab tools; nothing else uses it), the 15
emulator Deployments and their KEDA ScaledObjects, the browser image DaemonSet (one pod per node), the vCluster
template and the namespaces `moks-lab`, `moks-lab-1`..`moks-lab-4`. It touches no node (worker-3 included), no site
workload, `page-cache` (the site's own page cache) or the practice sandboxes.

The second change (Lab Job templates, policies and account) leaves these objects behind. Delete them **after** the
deploy of that change has rolled `seo-agent` (until then the old pod still mounts `seo-agent-lab-jobs`):

```bash
kubectl -n jithendar rollout status deploy/seo-agent        # the new agent pod is up first
kubectl -n jithendar get deploy/seo-agent -o yaml | grep -c seo-agent-lab-jobs   # expect 0
kubectl -n jithendar delete --ignore-not-found networkpolicy seo-lab-sandbox seo-lab-research seo-lab-k3s-ro seo-lab-k3s-ro-kube-api
kubectl -n jithendar delete --ignore-not-found configmap seo-agent-lab-jobs
kubectl -n jithendar delete --ignore-not-found serviceaccount seo-lab-k3s-ro
kubectl delete --ignore-not-found clusterrolebinding seo-lab-k3s-ro
kubectl delete --ignore-not-found clusterrole seo-lab-k3s-ro
kubectl -n jithendar get networkpolicy,cm,sa | grep -E 'seo-lab|lab-jobs'   # expect nothing
```

Flow-runs objects (`flow-runs-10-access.yaml`) are applied by hand or by k8s-deployments "Contabo k3s CI access",
never by this repository's CI, so a later run of that workflow no longer applies `seo-lab-k3s-ro` either.

Roll back: revert this change and merge it (CI applies the agent's settings and the seo-agent group again), then
apply the vCluster slots by hand or with k8s-deployments "Contabo k3s CI access" (`git show dea3d13:kubernetes/flow-runs-20-moks-lab.yaml | kubectl apply -f -`).
The tool cache refills itself on first use.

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
