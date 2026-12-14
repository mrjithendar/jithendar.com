"""scripts/rolling-update.py: a deploy pins moks-cms's images to their digests, hashes each workload's ConfigMaps, and
rolls only the workloads whose pod template changed. Nothing is restarted.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'

A made-up kubectl and registry; no cluster.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rolling-update.py"
spec = importlib.util.spec_from_file_location("rolling_update", SCRIPT)
ru = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ru  # dataclasses look the module up
spec.loader.exec_module(ru)

WEB = "ghcr.io/mrjithendar/moks-cms"
CREWS = "ghcr.io/mrjithendar/moks-cms-runner"
CATALOG = "ghcr.io/mrjithendar/practice-catalog:latest"
DIGESTS = {f"{WEB}:latest": "sha256:" + "a" * 64, f"{CREWS}:latest": "sha256:" + "b" * 64}


def deployment(name: str, image: str, init: str | None = None, config: list[str] = ()) -> dict:
    pod: dict = {"containers": [{"name": name, "image": image, "envFrom": [{"configMapRef": {"name": c}} for c in config]}]}
    if init:
        pod["initContainers"] = [{"name": "init", "image": init}]
    return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name, "namespace": "jithendar"},
            "spec": {"selector": {"matchLabels": {"app": name}}, "template": {"metadata": {"labels": {"app": name}}, "spec": pod}}}


def config_map(name: str, **data: str) -> dict:
    return {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": name, "namespace": "jithendar"}, "data": data}


def cronjob(image: str) -> dict:
    return {"kind": "CronJob", "metadata": {"name": "dispatcher"},
            "spec": {"jobTemplate": {"spec": {"template": {"spec": {"containers": [{"name": "t", "image": image}]}}}}}}


class Files:
    """Rendered groups in a temporary folder."""

    def __init__(self, **groups: list[dict]):
        self.dir = tempfile.TemporaryDirectory()
        self.paths = {}
        for name, docs in groups.items():
            path = Path(self.dir.name) / f"{name}.yaml"
            path.write_text(yaml.safe_dump_all(docs, sort_keys=False))
            self.paths[name] = path

    def read(self, name: str) -> list[dict]:
        return list(yaml.safe_load_all(self.paths[name].read_text()))

    def close(self) -> None:
        self.dir.cleanup()


def prepare(files: Files, resolve=lambda image: DIGESTS[image]) -> tuple[int, list[str]]:
    said: list[str] = []
    code = ru.prepare(list(files.paths.values()), [WEB, CREWS], resolve=resolve, say=said.append)
    return code, said


def by_name(docs: list[dict]) -> dict[str, dict]:
    return {d["metadata"]["name"]: d for d in docs}


def images(doc: dict) -> list[str]:
    pod = doc["spec"]["template"]["spec"]
    return [c["image"] for c in pod.get("initContainers", []) + pod["containers"]]


def annotation(doc: dict) -> str | None:
    return (doc["spec"]["template"].get("metadata") or {}).get("annotations", {}).get(ru.ANNOTATION)


class Prepare(unittest.TestCase):
    def setUp(self) -> None:
        self.files = Files(
            site=[deployment("jithendar-com", f"{WEB}:latest", init=CATALOG), deployment("jithendar-com-worker", f"{WEB}:latest", init=CATALOG)],
            agent=[config_map("seo-agent-config", LOG_LEVEL="INFO"), deployment("seo-agent", f"{CREWS}:latest", config=["seo-agent-config"]),
                   cronjob(f"{CREWS}:latest")],
        )
        self.addCleanup(self.files.close)

    def test_moks_cms_images_get_the_digest_their_tag_points_to_and_nothing_else_moves(self) -> None:
        asked: list[str] = []
        code, _ = prepare(self.files, resolve=lambda image: asked.append(image) or DIGESTS[image])
        self.assertEqual(0, code)
        site = by_name(self.files.read("site"))
        self.assertEqual([CATALOG, f"{WEB}@{DIGESTS[WEB + ':latest']}"], images(site["jithendar-com"]))
        self.assertEqual([CATALOG, f"{WEB}@{DIGESTS[WEB + ':latest']}"], images(site["jithendar-com-worker"]))
        agent = by_name(self.files.read("agent"))
        self.assertEqual([f"{CREWS}@{DIGESTS[CREWS + ':latest']}"], images(agent["seo-agent"]))
        # The CronJob starts a new pod each minute and pulls :latest itself; the release does not pin it either.
        self.assertEqual(f"{CREWS}:latest", agent["dispatcher"]["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]["image"])
        self.assertEqual(sorted(DIGESTS), sorted(asked), "each tag is read once")

    def test_a_digest_already_named_is_left_alone(self) -> None:
        pinned = f"{WEB}@sha256:{'c' * 64}"
        files = Files(site=[deployment("jithendar-com", pinned)])
        self.addCleanup(files.close)
        code, _ = prepare(files, resolve=lambda image: self.fail(f"asked for {image}"))
        self.assertEqual(0, code)
        self.assertEqual([pinned], images(files.read("site")[0]))

    def test_the_config_hash_follows_the_config_maps_a_workload_reads(self) -> None:
        prepare(self.files)
        agent = by_name(self.files.read("agent"))
        first = annotation(agent["seo-agent"])
        self.assertRegex(first or "", r"^[0-9a-f]{16}$")
        # The site reads no ConfigMap in these files (jithendar-com-public is created by hand): no annotation.
        self.assertIsNone(annotation(by_name(self.files.read("site"))["jithendar-com"]))

        changed = Files(agent=[config_map("seo-agent-config", LOG_LEVEL="DEBUG"), deployment("seo-agent", f"{CREWS}:latest", config=["seo-agent-config"])])
        self.addCleanup(changed.close)
        prepare(changed)
        self.assertNotEqual(first, annotation(changed.read("agent")[1]))

        same = Files(agent=[config_map("seo-agent-config", LOG_LEVEL="INFO"), deployment("seo-agent", f"{CREWS}:latest", config=["seo-agent-config"])])
        self.addCleanup(same.close)
        prepare(same)
        self.assertEqual(first, annotation(same.read("agent")[1]), "the same content gives the same hash: no rollout")

    def test_volumes_env_and_projected_config_maps_all_count(self) -> None:
        pod = {"containers": [{"env": [{"name": "A", "valueFrom": {"configMapKeyRef": {"name": "env-cm", "key": "a"}}}]}],
               "volumes": [{"name": "v", "configMap": {"name": "vol-cm"}},
                           {"name": "p", "projected": {"sources": [{"configMap": {"name": "proj-cm"}}, {"secret": {"name": "s"}}]}}]}
        self.assertEqual({"env-cm", "vol-cm", "proj-cm"}, ru.config_maps_read(pod))

    def test_a_digest_that_cannot_be_read_stops_before_anything_is_written(self) -> None:
        before = {name: path.read_text() for name, path in self.files.paths.items()}

        def down(image: str) -> str:
            raise ru.urllib.error.URLError("ghcr.io unreachable")

        code, said = prepare(self.files, resolve=down)
        self.assertEqual(1, code)
        self.assertTrue(any(line.startswith("::error::Could not read the digest") for line in said))
        self.assertEqual(before, {name: path.read_text() for name, path in self.files.paths.items()})

    def test_image_references(self) -> None:
        self.assertEqual((WEB, "latest"), ru.split(WEB))
        self.assertEqual((WEB, "pr-12"), ru.split(f"{WEB}:pr-12"))
        self.assertEqual((WEB, ""), ru.split(f"{WEB}@sha256:abc"))
        self.assertEqual(("registry:5000/x/y", "latest"), ru.split("registry:5000/x/y"))


class RealManifests(unittest.TestCase):
    """The manifests in kubernetes/: what a deploy pins and hashes."""

    def test_the_site_and_the_agent(self) -> None:
        files = Files(site=list(yaml.safe_load_all((ROOT / "kubernetes" / "30-jithendar-com.yaml").read_text())),
                      agent=[d for f in sorted((ROOT / "kubernetes").glob("seo-agent-*.yaml")) for d in yaml.safe_load_all(f.read_text()) if d])
        self.addCleanup(files.close)
        code, _ = prepare(files)
        self.assertEqual(0, code)
        site = by_name([d for d in files.read("site") if d.get("kind") == "Deployment"])
        self.assertEqual({"jithendar-com", "jithendar-com-worker"}, set(site))
        for d in site.values():
            self.assertEqual([CATALOG, f"{WEB}@{DIGESTS[WEB + ':latest']}"], images(d))
        agent = [d for d in files.read("agent") if d.get("kind") == "Deployment"]
        pool = ["lab-pool-localstack", "lab-pool-redpanda", "lab-pool-opensearch", "lab-pool-keycloak", "lab-pool-gcp", *(f"lab-pool-{n}" for n in ("rabbitmq", "nats", "clickhouse", "dex", "openldap", "prometheus", "otel", "kafka", "elasticsearch", "browser"))]
        self.assertEqual(["seo-agent", "lab-tool-cache", *pool], [d["metadata"]["name"] for d in agent])
        for d in agent[2:]:  # the emulator pool (moks-cms D-245): KEDA owns the count, images only the GHCR copies
            self.assertNotIn("replicas", d["spec"])
            self.assertTrue(all(c["image"].startswith("ghcr.io/mrjithendar/lab-emulators:") and "@sha256:" in c["image"] for c in d["spec"]["template"]["spec"]["containers"]))
        # The lab's tool cache (moks-cms D-225) runs the lab image, which the deploy does not pin: it keeps :latest.
        self.assertEqual(["ghcr.io/mrjithendar/moks-cms-lab:latest"], images(agent[1]))
        self.assertEqual([f"{CREWS}@{DIGESTS[CREWS + ':latest']}"], images(agent[0]))
        self.assertIsNotNone(annotation(agent[0]), "a change to seo-agent-config rolls the agent")
        # The flow run pod's template (a ConfigMap) keeps sha-{build}: the agent fills in its own build.
        job = by_name([d for d in files.read("agent") if d.get("kind") == "ConfigMap"])["seo-agent-flow-job"]
        self.assertIn("moks-cms-runner:sha-{build}", json.dumps(job))

    def test_the_deploy_never_restarts(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "deploy-kubernetes.yml").read_text()
        steps = "\n".join(line for line in workflow.splitlines() if not line.lstrip().startswith("#"))
        self.assertNotIn("rollout restart", steps)
        self.assertNotIn("rollout-restart", steps)
        self.assertEqual(2, steps.count(f"rolling-update.py prepare --image {WEB} --image {CREWS}"), "the plan and the deploy")
        self.assertIn("rolling-update.py apply", steps)


class FakeKubectl:
    """Live templates by workload; `apply` replaces those named in `applied`."""

    def __init__(self, live: dict[str, dict | None], applied: dict[str, dict], apply_rc: int = 0, not_ready: set[str] = frozenset()):
        self.live, self.applied, self.apply_rc, self.not_ready = dict(live), applied, apply_rc, not_ready
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess:
        self.calls.append(args)
        ok = lambda out="": subprocess.CompletedProcess(args, 0, out, "")  # noqa: E731
        if args[0] == "apply":
            if self.apply_rc:
                return subprocess.CompletedProcess(args, self.apply_rc, "", "forbidden")
            self.live.update(self.applied)
            return ok("deployment.apps/x configured")
        if args[2] == "get" and args[3] != "pods":
            template = self.live.get(args[3])
            if template is None:
                return ok("")
            return ok(json.dumps({"spec": {"selector": {"matchLabels": {"app": args[3].split("/")[1]}}, "template": template}}))
        if args[2:4] == ["rollout", "status"]:
            if args[4] in self.not_ready:
                return subprocess.CompletedProcess(args, 1, "", "timed out waiting for the condition")
            return ok(f'deployment "{args[4]}" successfully rolled out')
        if args[2:4] == ["get", "pods"]:
            return ok("NAME READY STATUS\nweb-1 0/1 CrashLoopBackOff")
        raise AssertionError(f"unexpected kubectl {args}")

    def waited(self) -> list[str]:
        return [c[4] for c in self.calls if c[2:4] == ["rollout", "status"]]


def template(image: str, config: str = "") -> dict:
    meta = {"labels": {"app": "x"}}
    if config:
        meta["annotations"] = {ru.ANNOTATION: config}
    return {"metadata": meta, "spec": {"containers": [{"name": "c", "image": image}]}}


class Apply(unittest.TestCase):
    def run_apply(self, kube: FakeKubectl, docs: list[dict]) -> tuple[ru.Result, list[str]]:
        files = Files(group=docs)
        self.addCleanup(files.close)
        said: list[str] = []
        return ru.apply(files.paths["group"], "jithendar", "5m", run=kube, say=said.append), said

    DOCS = [deployment("jithendar-com", "x"), deployment("jithendar-com-worker", "x"), config_map("c")]

    def test_only_a_changed_pod_template_is_rolled_and_waited_for(self) -> None:
        old, new = template(f"{WEB}@sha256:1"), template(f"{WEB}@sha256:2")
        kube = FakeKubectl({"deployment/jithendar-com": old, "deployment/jithendar-com-worker": old},
                           {"deployment/jithendar-com": new, "deployment/jithendar-com-worker": old})
        result, said = self.run_apply(kube, self.DOCS)
        self.assertTrue(result.ok)
        self.assertEqual(["deployment/jithendar-com"], kube.waited())
        self.assertEqual(["deployment/jithendar-com"], result.rolled)
        self.assertEqual(["deployment/jithendar-com-worker"], result.unchanged)
        self.assertNotIn("restart", " ".join(" ".join(c) for c in kube.calls))
        self.assertIn("Unchanged, not restarted: deployment/jithendar-com-worker", said)

    def test_a_deploy_that_changes_nothing_rolls_nothing(self) -> None:
        same = template(f"{WEB}@sha256:1", config="abc")
        kube = FakeKubectl({"deployment/jithendar-com": same, "deployment/jithendar-com-worker": same},
                           {"deployment/jithendar-com": same, "deployment/jithendar-com-worker": same})
        result, _ = self.run_apply(kube, self.DOCS)
        self.assertTrue(result.ok)
        self.assertEqual([], kube.waited())
        self.assertIn("Unchanged, not restarted: deployment/jithendar-com deployment/jithendar-com-worker", result.markdown())

    def test_a_new_workload_is_waited_for(self) -> None:
        kube = FakeKubectl({}, {"deployment/jithendar-com": template("x"), "deployment/jithendar-com-worker": template("x")})
        result, _ = self.run_apply(kube, self.DOCS)
        self.assertEqual(["deployment/jithendar-com", "deployment/jithendar-com-worker"], kube.waited())
        self.assertTrue(result.ok)

    def test_a_rollout_that_is_not_ready_fails_and_shows_its_pods(self) -> None:
        kube = FakeKubectl({"deployment/jithendar-com": template("a")}, {"deployment/jithendar-com": template("b")}, not_ready={"deployment/jithendar-com"})
        result, said = self.run_apply(kube, [deployment("jithendar-com", "x")])
        self.assertFalse(result.ok)
        self.assertEqual(["deployment/jithendar-com"], result.failed)
        self.assertTrue(any("::error::deployment/jithendar-com was not ready within 5m" in s for s in said))
        self.assertIn(["-n", "jithendar", "get", "pods", "-l", "app=jithendar-com", "-o", "wide"], kube.calls)

    def test_a_refused_apply_waits_for_nothing(self) -> None:
        kube = FakeKubectl({"deployment/jithendar-com": template("a")}, {}, apply_rc=1)
        result, said = self.run_apply(kube, [deployment("jithendar-com", "x")])
        self.assertFalse(result.ok)
        self.assertEqual([], kube.waited())
        self.assertIn("forbidden", result.error)

    def test_main_writes_the_summary(self) -> None:
        files = Files(group=[deployment("jithendar-com", "x")])
        self.addCleanup(files.close)
        same = template("a")
        kube = FakeKubectl({"deployment/jithendar-com": same}, {"deployment/jithendar-com": same})
        with tempfile.NamedTemporaryFile("r", suffix=".md") as summary, contextlib.redirect_stdout(io.StringIO()):
            original = ru.kubectl
            ru.kubectl = kube
            try:
                code = ru.main(["apply", "--namespace", "jithendar", "--summary", summary.name, str(files.paths["group"])])
            finally:
                ru.kubectl = original
            self.assertEqual(0, code)
            self.assertIn("### Rolling update: group", summary.read())


if __name__ == "__main__":
    unittest.main()
