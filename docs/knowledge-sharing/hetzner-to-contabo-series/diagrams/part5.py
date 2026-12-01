#!/usr/bin/env python3
"""Figure for Part 5, content/blog/k3s-cluster-migration-postgres-cutover.mdx.

    python3 docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/part5.py   # writes contabo-series-migration.drawio
    bash docs/knowledge-sharing/hetzner-to-contabo-series/diagrams/export.sh     # draw.io CLI → public/images/...

Everything in it comes from k8s-deployments: .github/workflows/migrate-cluster.yml, cluster-migration/ (README.md,
migrate.conf, migrate.sh, connect.sh, lib.sh, backup.sh, restore.sh). See ../evidence/part5.txt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, Diagram  # noqa: E402

HERE = Path(__file__).resolve().parent
ARROWS["next"] = ("#475569", 1.5, None, "Next step")
ARROWS["rollback"] = ("#b91c1c", 1.5, "3 3", "Rollback")
ARROWS["batch"] = ("#b45309", 1.5, "2 3", "Dump copied through the runner")


def migration():
    d = Diagram("contabo-series-migration", 1000, 780, "Migrate cluster: how the data moves from mk4 to contabo-k3s, and the cutover")

    # the workflow and its runner
    d.node("gha", "ops", 300, 44, 400, 64, "GitHub Actions: Migrate cluster",
           "workflow_dispatch: one step per run, master only",
           "check, secrets, stop, databases, volumes, start, compare")

    # the old cluster
    d.zone("old", "mk4 (Hetzner, arm64)", 20, 136, 330, 344, tone="cluster")
    d.node("oapi", "network", 35, 172, 300, 60, "k3s API", "kubeconfig from FROM_KUBECONFIG,", "reached directly")
    d.node("opg", "data", 35, 250, 300, 110, "postgres-cluster-1 (primary)",
           "pg_dumpall --globals-only", "pg_dump -Fc for each database",
           "checked with pg_restore -f /dev/null", "run detached inside the pod", shape="db")
    d.node("ostop", "security", 35, 374, 300, 92, "stop old / start old",
           "Argo CD auto-sync off, CronJobs", "suspended, KEDA paused, replicas 0;",
           "the old value is kept in the annotation", "cluster-migration/stopped")

    # the runner in the middle
    d.node("runner", "compute", 370, 172, 260, 92, "Runner: ubuntu-24.04-arm",
           "connect.sh: one kubeconfig with", "contexts mk4 and contabo-k3s;", "copies deleted with the runner")
    d.node("chunks", "ops", 370, 292, 260, 96, "lib.sh: chunked copy",
           "dumps, and volume tars from a", "busybox helper pod: 2 MB pieces", "over kubectl exec, each checked,",
           "the whole file checked by SHA-256")

    # the new cluster
    d.zone("new", "contabo-k3s (Contabo, amd64)", 650, 136, 330, 344, tone="cluster", corner="right")
    d.node("napi", "network", 665, 172, 300, 60, "k3s API: ADMIN_CIDRS only",
           "SSH tunnel as root to the control plane,", "127.0.0.1:16444, TLS name kept")
    d.node("npg", "data", 665, 250, 300, 110, "postgres-cluster-1 (primary)",
           "empty: pg_restore --single-transaction", "with data: restore beside, swap names,",
           "old copy kept as <db>_before_<time>", "then ANALYZE and count the tables", shape="db")
    d.node("nstop", "security", 665, 374, 300, 92, "stop new / start new",
           "the same STOP list from migrate.conf;", "start puts back exactly what stop",
           "saved, in reverse order")

    d.edge("gha", "runner", kind="control", exit=(0.5, 1), entry=(0.5, 0))
    d.edge("runner", "oapi", kind="sync", exit=(0, 0.3), entry=(1, 0.5))
    d.edge("runner", "napi", kind="sync", exit=(1, 0.3), entry=(0, 0.5))
    d.edge("opg", "chunks", kind="batch", exit=(1, 0.6), entry=(0, 0.5))
    d.edge("chunks", "npg", kind="batch", exit=(1, 0.5), entry=(0, 0.6))

    # the cutover, from cluster-migration/README.md phase 3
    d.zone("cut", "The cutover (phase 3 of the plan): the site is down for about 30-45 minutes", 20, 496, 960, 268,
           tone="risk")
    steps = [
        ("s1", "1. stop old", "the site goes down here;", "waits up to 10 min for Jobs"),
        ("s2", "2. stop new", "nothing on Contabo writes", "while the copy runs"),
        ("s3", "3. databases", "jithendar, litellm, moks:", "dump on mk4, restore here"),
        ("s4", "4. volumes", "Grafana, Qdrant, Open WebUI", "tar in checked 2 MB pieces"),
        ("s5", "5. start new", "puts back what stop saved", "on Contabo only"),
        ("s6", "6. compare", "mk4 workloads missing or", "not ready on Contabo"),
        ("s7", "7. smoke tests", "sign-in, images from R2,", "Grafana's Public org"),
        ("s8", "8. DNS at Cloudflare", "delete mk4-edge's A record;", "the 3 worker records stay"),
    ]
    xs = [38, 272, 506, 740]
    for i, (sid, title, *lines) in enumerate(steps):
        row, col = divmod(i, 4)
        d.node(sid, "client", xs[col], 526 + row * 86, 222, 62, title, *lines)
    for a, b in (("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s5", "s6"), ("s6", "s7"), ("s7", "s8")):
        d.edge(a, b, kind="next", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("s4", "s5", kind="next", exit=(0.5, 1), entry=(0.5, 0), via=[(851, 600), (149, 600)])

    d.node("rb", "security", 520, 690, 460, 58, "Rollback, until Hetzner is deleted",
           "point DNS back at mk4-edge, then start old;", "anything written on Contabo meanwhile is lost")
    d.edge("s8", "rb", kind="rollback", exit=(0.5, 1), entry=((851 - 520) / 460, 0))
    d.text("rbnote", 38, 692, 460, 56,
           "Before the cutover: the workers' records join mk4's in Cloudflare's<br>round-robin, and the Contabo apps run "
           "on a trial copy of the<br>databases (30 November, 13:00 UTC, 58 MB) while mk4 keeps serving.",
           size=11)

    d.legend(780, labels={"ops": "Workflow and scripts", "compute": "Runner", "network": "Kubernetes API",
                          "data": "PostgreSQL", "security": "Stop, start, rollback", "client": "Cutover step"})
    return d


def main():
    d = migration()
    (HERE / f"{d.name}.drawio").write_text(d.xml())
    print("wrote", d.name, f"{d.w}x{d.h}")


if __name__ == "__main__":
    main()
