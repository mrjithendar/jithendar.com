# k3s server restart loop on Contabo (1 December 2026)

Evidence and figures for `content/blog/k3s-restart-loop-gatekeeper-validatingadmissionpolicy-postmortem.mdx`. Gatekeeper's
generated ValidatingAdmissionPolicies (`failurePolicy: Fail`, every resource, parameters from Gatekeeper's own CRDs)
refused k3s's writes while its API server started. The k3s server on master-1 exited 84 times between 10:31:41 and
10:45:12 UTC, and 10 times on 30 November between 12:07:53 and 12:10:15. The fix is k8s-deployments #86.

## evidence/

Everything was collected read-only between 10:37 and 11:00 UTC the same day. Public addresses are replaced with
`<public-ip>`, and Contabo host names with the node name.

| File | What | How |
|---|---|---|
| `k3s-lifecycle.txt` | Every start, stop, restart and fatal exit of the k3s server since 30 Nov 11:00, with per-day totals | master-1's `/var/log/syslog` through the kubelet (`kubectl get --raw /api/v1/nodes/master-1/proxy/logs/syslog`), CET converted to UTC |
| `journal.txt` | What I ran on master-1 during the outage and what it printed; the commands that broke the loop | `ssh`, `systemctl status`, `journalctl -u k3s`, `free`, `df` |
| `probes.txt` | kubectl from my laptop during the outage: refused / not ready in turns, node conditions, the newest event | `kubectl get --raw /readyz`, `kubectl get node`, `kubectl get events` |
| `policies.txt` | The ValidatingAdmissionPolicies and bindings with creation times, Gatekeeper's image and flags, CRD counts at each restart, one generated policy trimmed | `kubectl get validatingadmissionpolicies,...`, after recovery |
| `workflow.txt` | Every Create Contabo k3s run since the policies existed, the job times of the two that restarted k3s, the k3s-ansible task that restarts it, the unrelated worker-1 error | `gh run list`, `gh run view`, job logs, k3s-ansible f6b040a1 |
| `cluster.txt` | What the outage did to workloads: site responses by status before/during/after, CronJobs, pods that restarted, the policies the workaround switched off | `kubectl logs -c web`, `kubectl get cronjob,pods` |

## diagrams/

`build_diagrams.py` writes the four `.drawio` files from the numbers above (`drawio_model.py` is the shared writer from
`../worker1-oom`). `export.sh` renders them with the draw.io desktop CLI into `public/images/k3s-restart-loop/`:

```bash
python3 docs/knowledge-sharing/k3s-restart-loop/diagrams/build_diagrams.py
DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io bash docs/knowledge-sharing/k3s-restart-loop/diagrams/export.sh
```

| Figure | Shows |
|---|---|
| `k3s-restart-loop-cycle` (cover) | The six-step loop, both days' counts, what broke it |
| `k3s-restart-loop-policy` | What one generated policy matches, and the five writes k3s had refused while starting |
| `k3s-restart-loop-timeline` | Four lanes, twelve numbered events on 1 December, and the 30 November loop |
| `k3s-restart-loop-followups` | Causes and the follow-up for each |

When a follow-up lands, update the article's table and `FIXES` in `build_diagrams.py`, then rebuild.
