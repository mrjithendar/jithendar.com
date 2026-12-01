#!/usr/bin/env python3
"""Figures for content/blog/k3s-restart-loop-gatekeeper-validatingadmissionpolicy-postmortem.mdx (1 December 2026).

    python3 docs/knowledge-sharing/k3s-restart-loop/diagrams/build_diagrams.py   # writes the .drawio files
    bash docs/knowledge-sharing/k3s-restart-loop/diagrams/export.sh              # draw.io CLI → public/images/k3s-restart-loop/

If you edit a .drawio file by hand, run only export.sh afterwards. Running this script overwrites the edits.

Every time and number comes from ../evidence (master-1's syslog, the workflow runs, the policies, the site's log).
Times are UTC.
"""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, FONT, TEXT, Diagram  # noqa: E402

ARROWS["next"] = ("#475569", 1.5, None, "Next step")
ARROWS["fixes"] = ("#0f766e", 1.5, "8 4", "Addressed by")

HERE = Path(__file__).resolve().parent
RED, RED_FILL, AMBER, AMBER_FILL, BLUE, BLUE_FILL = "#b91c1c", "#fecaca", "#b45309", "#fde68a", "#1d4ed8", "#bfdbfe"
GREY, GREY_FILL, GREEN, GREEN_FILL = "#64748b", "#e2e8f0", "#047857", "#bbf7d0"


# 1. The loop (cover) --------------------------------------------------------------------------------
def cycle():
    d = Diagram("k3s-restart-loop-cycle", 960, 560,
                "Why k3s kept restarting: Gatekeeper's policies refused k3s's own writes while it started")
    w, h = 280, 96
    xs, y1, y2 = (20, 340, 660), 64, 244
    d.node("a", "compute", xs[0], y1, w, h, "1. systemd starts k3s", "the API server, the controllers and",
           "the kubelet run in one process", align="left")
    d.node("b", "compute", xs[1], y1, w, h, "2. The API server comes up", "constraint CRDs not discovered yet:",
           "the policies' paramKind is unknown", align="left")
    d.node("c", "compute", xs[2], y1, w, h, "3. k3s updates its own CRDs", "addons.k3s.cattle.io,",
           "etcdsnapshotfiles.k3s.cattle.io", align="left")
    d.node("dd", "security", xs[2], y2, w, h, "4. Gatekeeper's policy says no", "failurePolicy Fail and a paramKind",
           "it cannot find: refuse every write", align="left")
    d.node("e", "compute", xs[1], y2, w, h, "5. k3s exits: level=fatal", "failed to start controllers:",
           "failed to update crd, forbidden", align="left")
    d.node("f", "compute", xs[0], y2, w, h, "6. systemd: Restart=always", "starts k3s again 5 seconds later,",
           "and step 2 begins from scratch", align="left")
    d.edge("a", "b", kind="next", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("b", "c", kind="next", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("c", "dd", kind="next", exit=(0.5, 1), entry=(0.5, 0))
    d.edge("dd", "e", kind="next", exit=(0, 0.5), entry=(1, 0.5))
    d.edge("e", "f", kind="next", exit=(0, 0.5), entry=(1, 0.5))
    d.edge("f", "a", kind="next", exit=(0.5, 0), entry=(0.5, 1))
    d.marker(1, xs[2] + w - 4, y2 + 4)
    d.text("loop", xs[1], y1 + h + 22, w, 40, "<b>about 9 seconds per turn</b><br>the port opens, then closes again",
           color=RED, align="center")

    y3 = 384
    d.node("n1", "data", 20, y3, 295, 104, "1 December: 84 restarts", "10:31:41 to 10:45:12 UTC, 13 min 31 s;",
           "the API answered for seconds at a", "time, never long enough to finish", "starting", align="left")
    d.node("n2", "data", 333, y3, 295, 104, "30 November: 10 restarts", "12:07:53 to 12:10:15 UTC, 2 min 22 s;",
           "the 11th start got through on its", "own. Nothing recorded it as a", "failure, so I never saw it", align="left")
    d.node("n3", "ops", 646, y3, 294, 104, "What broke the loop", "10:45:09: k3s config file with",
           "disable-admission-plugins=", "ValidatingAdmissionPolicy; then", "Gatekeeper makes no policies", align="left")
    d.legend(510, labels={"compute": "k3s and systemd", "security": "Admission policy", "data": "Measured",
                          "ops": "Way out"}, failure=True)
    return d


# 2. What the policy matched, and what k3s writes while starting -------------------------------------
REQUESTS = [  # id, title, result, fatal
    ("r1", "CRD addons.k3s.cattle.io, UPDATE", "denied: k3s exits (level=fatal)", True),
    ("r2", "Lease apiserver-..., CREATE", "denied, retried at 200 ms to 1.6 s", False),
    ("r3", "Lease master-1, UPDATE", "denied: the node heartbeat fails", False),
    ("r4", "Event: Starting kubelet", "rejected, not retried", False),
    ("r5", "Node master-1 labels, UPDATE", "denied, logged", False),
]


def policy():
    d = Diagram("k3s-restart-loop-policy", 960, 490, "What one generated policy matched, and what k3s writes while it starts")
    d.text("h1", 20, 44, 300, 18, "<b>k3s, in its first seconds</b>", color=TEXT)
    d.text("h2", 370, 44, 240, 18, "<b>API server admission</b>", color=TEXT)
    d.text("h3", 660, 44, 280, 18, "<b>The policy (one of four)</b>", color=TEXT)
    y = 70
    for rid, title, result, fatal in REQUESTS:
        d.node(rid, "client", 20, y, 300, 56, title, result, align="left")
        if fatal:
            d.marker(1, 20 + 300 - 4, y + 4)
        y += 68
    d.node("api", "compute", 370, 148, 240, 112, "kube-apiserver, just started", "the policy plugin syncs policies:",
           "paramKind not resolvable yet,", "so: failed to configure policy;", "failurePolicy Fail: deny", align="left")
    for rid, *_ in REQUESTS:
        d.edge(rid, "api", kind="sync", exit=(1, 0.5), entry=(0, 0.5))
    d.node("pol", "security", 660, 120, 280, 168, "gatekeeper-k8spsphostfilesystem", "created 2026-11-30 11:14:45 UTC",
           "failurePolicy: Fail", "paramKind: K8sPSPHostFilesystem", "  (constraints.gatekeeper.sh, a CRD)",
           "rules: CREATE, UPDATE on */*", "namespaceSelector: namespaced only", "+ 3 more, one per CEL template",
           align="left")
    d.edge("api", "pol", kind="sync", exit=(1, 0.5), entry=(0, 0.5))
    d.text("note1", 370, 302, 570, 64,
           "<b>Cluster-scoped objects always match.</b> The namespaceSelector only filters namespaced objects, so a CRD, "
           "a Node and the leases in kube-system all fall under rules that say CREATE and UPDATE on every resource.",
           color=TEXT)
    d.text("note2", 370, 376, 570, 64,
           "<b>Only while starting.</b> Once the API server has discovered the constraint CRDs, the same policies "
           "evaluate normally and only refuse Pods that break them. k3s exits before discovery finishes, and every "
           "restart starts discovery again.", color=TEXT)
    d.legend(456, labels={"client": "Request from k3s", "compute": "API server", "security": "Admission policy"},
             failure=True)
    return d


# 3. Timeline ----------------------------------------------------------------------------------------
T0_MIN, X0, PX = 10 * 60 + 28, 150, 31.0  # 10:28 at x=150; 31 px per minute → 10:54 at x=956 (page 980)


def tx(hhmmss):
    parts = [int(p) for p in hhmmss.split(":")]
    h, m, s = (parts + [0])[:3]
    return round(X0 + (h * 60 + m - T0_MIN + s / 60) * PX)


EVENTS = [  # number, lane, time, text (the article's timeline table repeats these)
    (1, "me", "10:29:17", "Started Create Contabo k3s, scope cluster and infrastructure"),
    (2, "k3s", "10:31:41", "k3s-ansible restarts the k3s server on master-1 (state: restarted, on every run)"),
    (3, "k3s", "10:31:47", "First fatal exit: failed to update crd addons.k3s.cattle.io, forbidden by a Gatekeeper policy"),
    (4, "wf", "10:32:04", "Control-plane job passes: k3s-ansible only waited for the port to open"),
    (5, "wf", "10:32:25", "worker-1 fails on an unrelated GitHub error (code 618); workers 2 and 3 wait for the server"),
    (6, "me", "10:37:06", "kubectl: connection refused and apiserver not ready, taking turns"),
    (7, "me", "10:42:07", "Read the journal on master-1: forbidden by ValidatingAdmissionPolicy; memory and disk fine"),
    (8, "me", "10:45:09", "Wrote 90-no-vap.yaml (the policy check off) and restarted k3s"),
    (9, "k3s", "10:45:12", "k3s starts and stays up, after 84 fatal exits"),
    (10, "wf", "10:45:26", "workers 2 and 3 finish: their k3s agents reach the server"),
    (11, "me", "10:46:15", "Re-ran worker-1"),
    (12, "wf", "10:53:11", "The run is green: check 10:49:21, infrastructure 10:53:11"),
]
GOOD, TRIGGER = (9, 10, 12), (2,)


def event_dot(d, id, n, cx, cy, fill):
    style = "ellipse;" + d.style(html=1, fillColor=fill, strokeColor="#ffffff", strokeWidth=2, fontColor="#ffffff",
                                 fontStyle=1, fontFamily=FONT, fontSize=11, align="center", verticalAlign="middle")
    d._add(id, str(n), style, cx - 11, cy - 11, 22, 22)


def timeline():
    d = Diagram("k3s-restart-loop-timeline", 980, 790,
                "1 December 2026 (UTC): what I did, what the k3s server did, and what the workflow showed")
    lanes = {"me": (52, "What I did"), "k3s": (128, "k3s server on master-1"), "wf": (204, "Workflow jobs"),
             "site": (280, "Site and cluster")}
    lane_h = 64
    for key, (y, label) in lanes.items():
        d.rect(f"lane-{key}", X0 - 10, y, tx("10:54") - X0 + 14, lane_h, "#f8fafc", "#e2e8f0")
        d.text(f"lane-{key}-t", 20, y + 8, 120, 48, f"<b>{escape(label)}</b>", color=TEXT)

    yk = lanes["k3s"][0]
    d.rect("k-ok1", X0, yk + 40, tx("10:31:41") - X0, 10, GREEN_FILL, GREEN)
    d.rect("k-loop", tx("10:31:41"), yk + 40, tx("10:45:12") - tx("10:31:41"), 10, RED_FILL, RED)
    d.text("k-loop-t", tx("10:31:41") + 4, yk + 52, 330, 14, "<b>restart loop: 84 fatal exits, 13 min 31 s</b>",
           size=11, color=RED)
    d.rect("k-ok2", tx("10:45:12"), yk + 40, tx("10:54") - tx("10:45:12"), 10, GREEN_FILL, GREEN)

    yw = lanes["wf"][0]
    d.rect("w-cp", tx("10:29:25"), yw + 34, tx("10:32:04") - tx("10:29:25"), 8, BLUE_FILL, BLUE)
    d.rect("w-wait", tx("10:32:11"), yw + 34, tx("10:45:26") - tx("10:32:11"), 8, AMBER_FILL, AMBER)
    d.text("w-wait-t", tx("10:33:30"), yw + 44, 300, 14, "workers 2 and 3: waiting for the server", size=11, color=AMBER)
    d.rect("w-rerun", tx("10:46:25"), yw + 34, tx("10:48:21") - tx("10:46:25"), 8, BLUE_FILL, BLUE)
    d.rect("w-rest", tx("10:48:29"), yw + 34, tx("10:53:11") - tx("10:48:29"), 8, GREEN_FILL, GREEN)

    yv = lanes["site"][0]
    d.rect("s-site", X0, yv + 24, tx("10:54") - X0, 8, GREEN_FILL, GREEN)
    d.text("s-site-t", X0 + 4, yv + 3, 560, 14,
           "jithendar.com kept serving from pods already running (500s only from a separate Next.js bug)", size=11,
           color=GREEN)
    d.rect("s-ctl", tx("10:31:41"), yv + 44, tx("10:45:12") - tx("10:31:41"), 8, RED_FILL, RED)
    d.text("s-ctl-t", tx("10:45:12") + 6, yv + 36, 250, 14, "no controllers: nothing scheduled,", size=11, color=RED)
    d.text("s-ctl-t2", tx("10:45:12") + 6, yv + 48, 250, 14, "no CronJobs, no scaling", size=11, color=RED)

    colours = {"me": BLUE, "k3s": "#475569", "wf": AMBER}
    last_x = {}
    for n, lane, at, _ in EVENTS:
        y = lanes[lane][0] + 18 if lane != "me" else lanes[lane][0] + 32
        x = tx(at)
        if lane in last_x and x - last_x[lane] < 26:
            x = last_x[lane] + 26
        last_x[lane] = x
        fill = GREEN if n in GOOD else (RED if n in TRIGGER or n == 3 else colours[lane])
        event_dot(d, f"ev{n}", n, x, y, fill)

    ya = 358
    d.rect("axis", X0, ya, tx("10:54") - X0, 2, GREY)
    for mm in range(28, 55, 2):
        x = tx(f"10:{mm:02d}")
        d.rect(f"tick{mm}", x - 1, ya - 4, 2, 10, GREY)
        d.text(f"tick{mm}-t", x - 20, ya + 8, 40, 16, f"10:{mm:02d}", size=11, align="center")

    y = 400
    for n, lane, at, text in EVENTS:
        fill = GREEN if n in GOOD else (RED if n in TRIGGER or n == 3 else colours[lane])
        event_dot(d, f"lst{n}", n, 31, y + 9, fill)
        d.text(f"lst{n}-t", 50, y, 910, 18, f"<b>{at}</b>  {escape(text)}", color=TEXT)
        y += 26
    d.text("note", 20, y + 8, 940, 52,
           "<b>The day before:</b> on 30 November at 12:07:53 the same restart started the same loop. It ended on its "
           "own at 12:10:15 after 10 fatal exits, and that run's control-plane job had already passed at 12:09:07, in "
           "the middle of the loop. Nothing went red, so I never saw it.", color=TEXT)
    return d


# 4. Causes and follow-ups ---------------------------------------------------------------------------
CAUSES = [
    ("c1", "Policies that fail closed on everything", "Gatekeeper generated four: failurePolicy Fail,",
     "every resource, parameters from a CRD"),
    ("c2", "Every run restarts the server", "k3s-ansible restarts k3s even when nothing",
     "changed: each run rolled the dice"),
    ("c3", "Green while broken", "the job waited for the port only; the",
     "workers then waited without a message"),
    ("c4", "Nobody was told", "no alert for the API server; I found it",
     "through a stuck job and kubectl"),
    ("c5", "The way out has a cost", "90-no-vap.yaml turns off every policy,",
     "practice-programming's sandbox rules too"),
]
FIXES = [
    ("f1", "No generated policies", "Gatekeeper values: both flags false; it",
     "deletes its own (k8s-deployments #86)"),
    ("f2", "Check before the restart", "admission-guard.yml stops on a blocking",
     "policy (#86); restart only on change (open)"),
    ("f3", "Stay up 30 seconds, or fail", "server-ready.yml: /readyz six times in a",
     "row, else print the fatal error (#86)"),
    ("f4", "An alert from outside", "probe the API from outside the cluster",
     "and tell me when it stops answering (open)"),
    ("f5", "Turn the check back on", "infrastructure run, then a cluster run",
     "that removes the file (after #86 merges)"),
]


def followups():
    d = Diagram("k3s-restart-loop-followups", 960, 640, "What turned one restart into a 13-minute outage, and what I am changing")
    d.text("hc", 20, 46, 400, 18, "<b>What let it happen</b>", color=TEXT)
    d.text("hf", 540, 46, 400, 18, "<b>Follow-up</b>", color=TEXT)
    y = 72
    for (cid, ct, *cl), (fid, ft, *fl) in zip(CAUSES, FIXES):
        d.node(cid, "security", 20, y, 380, 84, ct, *cl, align="left")
        d.node(fid, "ops", 540, y, 400, 84, ft, *fl, align="left")
        d.edge(cid, fid, kind="fixes", exit=(1, 0.5), entry=(0, 0.5))
        y += 100
    d.legend(y + 6, labels={"security": "Cause", "ops": "Follow-up"})
    return d


def main():
    for build in (cycle, policy, timeline, followups):
        d = build()
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print("wrote", d.name)


if __name__ == "__main__":
    main()
