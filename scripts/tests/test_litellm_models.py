"""Tests for scripts/litellm-models.py against a stand-in for LiteLLM's API on 127.0.0.1. No network, no cluster.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'

The stand-in follows LiteLLM 1.111 (where the script was also run by hand): /credentials, /model/info, /model/new,
/team/list, /team/update, /key/list, /key/update, /chat/completions.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "litellm-models.py"
MASTER = "sk-master-key-of-the-stand-in-only"

SPEC = {
    "team": "site",
    "keys": ["site-web", "site-agent"],
    "models": [
        {"name": "chat-alias", "model": "anthropic/claude-x", "credential": "anthropic-key"},
        {"name": "image-alias", "model": "gemini/image-x", "credential": "gemini-key", "mode": "image_generation"},
    ],
}


class Gateway:
    """What the stand-in holds, and what it was asked to change."""

    def __init__(self) -> None:
        self.credentials = ["anthropic-key", "gemini-key"]
        self.models: dict[str, dict] = {}
        self.team = {"team_id": "t1", "team_alias": "site", "models": ["old-name"]}
        self.keys = {
            "site-web": {"key_alias": "site-web", "team_id": "t1", "token": "a" * 64, "models": ["old-name"]},
            "site-agent": {"key_alias": "site-agent", "team_id": "t1", "token": "b" * 64, "models": []},
        }
        self.writes: list[tuple[str, dict]] = []
        self.chat_error: str | None = None


def handler_for(gateway: Gateway):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:  # keep the test output quiet
            pass

        def answer(self, status: int, payload) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def authorised(self) -> bool:
            if self.headers.get("Authorization") == f"Bearer {MASTER}":
                return True
            self.answer(401, {"error": {"message": "Authentication Error"}})
            return False

        def do_GET(self) -> None:
            if not self.authorised():
                return
            url = urlsplit(self.path)
            if url.path == "/credentials":
                self.answer(200, {"credentials": [{"credential_name": n} for n in gateway.credentials]})
            elif url.path == "/model/info":
                self.answer(200, {"data": [{"model_name": n, "litellm_params": p} for n, p in gateway.models.items()]})
            elif url.path == "/team/list":
                self.answer(200, [gateway.team])
            elif url.path == "/key/list":
                key = gateway.keys.get(parse_qs(url.query)["key_alias"][0])
                self.answer(200, {"keys": [key] if key else []})
            else:
                self.answer(404, {"detail": "Not Found"})

        def do_POST(self) -> None:
            if not self.authorised():
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/chat/completions":
                if gateway.chat_error:
                    return self.answer(401, {"error": {"message": gateway.chat_error}})
                return self.answer(200, {"choices": [{"message": {"content": "OK"}}]})
            gateway.writes.append((self.path, body))
            if self.path == "/model/new":
                gateway.models[body["model_name"]] = body["litellm_params"]
            elif self.path == "/team/update":
                gateway.team["models"] = body["models"]
            elif self.path == "/key/update":
                next(k for k in gateway.keys.values() if k["token"] == body["key"])["models"] = body["models"]
            self.answer(200, {})

    return Handler


class LitellmModels(unittest.TestCase):
    def setUp(self) -> None:
        self.gateway = Gateway()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(self.gateway))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def run_script(self, *args: str, spec: dict = SPEC, key: str = MASTER) -> subprocess.CompletedProcess:
        file = Path(self.dir.name) / "models.json"
        file.write_text(json.dumps(spec), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_STEP_SUMMARY"}
        env["LITELLM_MASTER_KEY"] = key
        url = f"http://127.0.0.1:{self.server.server_address[1]}"
        done = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", url, "--file", str(file), *args],
            env=env, capture_output=True, text=True, timeout=60, check=False,
        )
        self.assertNotIn(MASTER, done.stdout + done.stderr)
        return done

    def test_without_apply_nothing_changes(self) -> None:
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.gateway.writes, [])
        self.assertIn("would be created", done.stdout)

    def test_apply_creates_models_then_allows_them_team_first(self) -> None:
        done = self.run_script("--apply", "--test")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(
            [path for path, _ in self.gateway.writes], ["/model/new", "/model/new", "/team/update", "/key/update"]
        )
        self.assertEqual(
            self.gateway.models["chat-alias"],
            {"model": "anthropic/claude-x", "litellm_credential_name": "anthropic-key"},
        )
        self.assertEqual(self.gateway.writes[1][1]["model_info"], {"mode": "image_generation"})
        # Added to, never replaced; a list that allows everything stays empty.
        self.assertEqual(self.gateway.team["models"], ["old-name", "chat-alias", "image-alias"])
        self.assertEqual(self.gateway.keys["site-web"]["models"], ["old-name", "chat-alias", "image-alias"])
        self.assertEqual(self.gateway.keys["site-agent"]["models"], [])
        # Only what an update must change is sent: no budget.
        self.assertEqual(set(self.gateway.writes[2][1]), {"team_id", "models"})
        self.assertEqual(set(self.gateway.writes[3][1]), {"key", "models"})
        self.assertRegex(done.stdout, r"chat-alias +answered")
        self.assertRegex(done.stdout, r"image-alias +not tested")

    def test_a_second_run_changes_nothing_and_keeps_an_edited_model(self) -> None:
        self.run_script("--apply")
        self.gateway.models["chat-alias"]["model"] = "anthropic/changed-in-the-ui"
        self.gateway.writes.clear()
        done = self.run_script("--apply")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.gateway.writes, [])
        self.assertIn("exists, kept: anthropic/changed-in-the-ui (the file says anthropic/claude-x", done.stdout)

    def test_a_missing_credential_stops_before_any_change(self) -> None:
        self.gateway.credentials = ["anthropic-key"]
        done = self.run_script("--apply")
        self.assertEqual(done.returncode, 2)
        self.assertIn("no credential gemini-key", done.stderr)
        self.assertEqual(self.gateway.writes, [])

    def test_a_missing_key_fails_the_run_after_the_rest(self) -> None:
        del self.gateway.keys["site-agent"]
        done = self.run_script("--apply")
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stdout, r"site-agent +FAILED: no such key")
        self.assertIn("chat-alias", self.gateway.keys["site-web"]["models"])

    def test_an_error_is_printed_without_keys(self) -> None:
        self.gateway.chat_error = f"Incorrect API key sk-proj-abc***XYZ (hash {'c' * 64}) ?key=AIzaSyFake123"
        done = self.run_script("--apply", "--test")
        self.assertEqual(done.returncode, 1)
        self.assertIn("Incorrect API key [hidden]", done.stdout)
        for secret in ("sk-proj", "c" * 64, "AIza"):
            self.assertNotIn(secret, done.stdout + done.stderr)

    def test_a_wrong_master_key_stops(self) -> None:
        done = self.run_script("--apply", key="sk-wrong")
        self.assertEqual(done.returncode, 2)
        self.assertIn("HTTP 401", done.stderr)

    def test_the_file_takes_no_unknown_field(self) -> None:
        spec = {**SPEC, "models": [{**SPEC["models"][0], "api_key": "sk-never-here"}]}
        done = self.run_script("--check", spec=spec)
        self.assertEqual(done.returncode, 2)
        self.assertIn("unknown field(s) api_key", done.stderr)


class TheSitesList(unittest.TestCase):
    def test_it_is_valid_and_has_every_alias_the_manifests_name(self) -> None:
        done = subprocess.run([sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        names = {m["name"] for m in json.loads((ROOT / "litellm" / "models.json").read_text(encoding="utf-8"))["models"]}
        manifest = (ROOT / "kubernetes" / "seo-agent-40-seo-agent.yaml").read_text(encoding="utf-8")
        crews = json.loads(re.search(r"^\s*SEO_CREW_MODELS: '(.*)'$", manifest, re.MULTILINE).group(1))
        # moks-cms's defaults (LITELLM_MODEL, LITELLM_MODEL_FAST) and what this site gives its crews.
        wanted = {"cms-claude-sonnet-latest", "ops-claude-haiku-latest", *crews.values()}
        self.assertEqual(wanted - names, set())


if __name__ == "__main__":
    unittest.main()
