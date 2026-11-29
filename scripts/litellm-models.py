#!/usr/bin/env python3
"""Create in LiteLLM the models this site asks for (litellm/models.json), and allow them for its team and keys.

  LITELLM_MASTER_KEY=sk-… scripts/litellm-models.py [options]

Without --apply nothing changes: it says what it would do. With --apply, in this order:

1. Models: each name in the file that LiteLLM does not have is added (POST /model/new) with its provider model and the
   name of a credential already stored in LiteLLM (Models + Endpoints → LLM Credentials). No provider API key passes
   through here. A name LiteLLM already has is left as it is, whatever it points at: change it in the Admin UI.
2. The team, then its keys: the file's names are added to the models each may use. Nothing is taken off a list, and a
   list that already allows every model stays as it is. No budget is set or changed.

The team and the keys must exist (moks-rag scripts/issue-litellm-keys.sh creates them).

Options:
  --apply      make the changes
  --test       send one tiny request (a fraction of a cent) to each of the file's chat models
  --check      only check the file; no network, no key
  --url URL    LiteLLM (default: $LITELLM_URL, else https://jithendar.com/llm)
  --file PATH  default: litellm/models.json

The master key is read from LITELLM_MASTER_KEY and is never printed. This repository's workflow logs are public, so an
error from LiteLLM is printed without anything that looks like a key.

Exit status: 0 done (or nothing to do); 1 a model, a list or a test failed; 2 the run could not go on.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_URL = "https://jithendar.com/llm"
MODES = ("chat", "image_generation", "video_generation")
REQUIRED = ("name", "model", "credential")
# What a list may hold that already allows every model it could: adding names to it would narrow nothing and say nothing.
ALLOWS_ALL = {"all-proxy-models", "all-team-models"}
SECRETS = re.compile(r"sk-[\w*.\-]+|AIza[\w*\-]+|\b[0-9a-fA-F]{32,}\b|Bearer\s+\S+|(?<=key=)[^&\s\"']+")


class Failed(Exception):
    """One request to LiteLLM failed."""


class Stop(Exception):
    """The run cannot go on (exit status 2)."""


def redact(text: str) -> str:
    return SECRETS.sub("[hidden]", text)


def reason(body: bytes) -> str:
    """What an error answer says, on one line, without keys."""
    text = body.decode(errors="replace").strip()
    try:
        payload = json.loads(text)
        error = payload.get("error", payload.get("detail", payload))
        if isinstance(error, dict):
            error = error.get("message") or error.get("error") or error
        text = error if isinstance(error, str) else json.dumps(error)
    except (ValueError, AttributeError):
        if text.startswith("<"):
            return "a web page, not LiteLLM (Cloudflare or a proxy in front of it)"
    return " ".join(redact(text).split())[:300]


class Api:
    def __init__(self, url: str, key: str):
        self.url = url.rstrip("/")
        self.key = key

    def call(self, method: str, path: str, body: dict | None = None, timeout: int = 30) -> dict | list:
        request = urllib.request.Request(
            self.url + path,
            data=None if body is None else json.dumps(body).encode(),
            method=method,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "litellm-models",
            },
        )
        what = f"{method} {path.split('?')[0]}"
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            raise Failed(f"{what}: HTTP {error.code}: {reason(error.read())}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            raise Failed(f"{what}: no answer from {self.url}: {getattr(error, 'reason', error)}") from None
        except ValueError:
            raise Failed(f"{what}: the answer is not JSON: is {self.url} LiteLLM?") from None


def load(path: Path) -> dict:
    """The file, checked. Unknown fields are refused: a typo, or a key pasted into a public repository."""
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Stop(f"{path}: {error}") from None
    problems = []
    if not isinstance(spec, dict) or set(spec) != {"team", "keys", "models"}:
        raise Stop(f'{path}: expected exactly "team", "keys" and "models"')
    if not isinstance(spec["team"], str) or not spec["team"]:
        problems.append('"team" must be a name')
    if not isinstance(spec["keys"], list) or not all(isinstance(k, str) and k for k in spec["keys"]):
        problems.append('"keys" must be a list of key aliases')
    if not isinstance(spec["models"], list) or not spec["models"]:
        raise Stop(f'{path}: "models" must be a list with at least one model')
    seen = set()
    for number, model in enumerate(spec["models"], 1):
        if not isinstance(model, dict):
            problems.append(f"model {number} is not an object")
            continue
        label = model.get("name") or f"model {number}"
        unknown = sorted(set(model) - {*REQUIRED, "mode"})
        if unknown:
            problems.append(f"{label}: unknown field(s) {', '.join(unknown)}")
        for field in REQUIRED:
            if not isinstance(model.get(field), str) or not model[field]:
                problems.append(f'{label}: "{field}" is missing')
        if isinstance(model.get("model"), str) and "/" not in model["model"]:
            problems.append(f'{label}: "model" must be provider/model, such as anthropic/…')
        if "mode" in model and model["mode"] not in MODES:
            problems.append(f'{label}: "mode" must be one of {", ".join(MODES)}')
        if label in seen:
            problems.append(f"{label} is listed twice (LiteLLM would answer with both in turn)")
        seen.add(label)
    if problems:
        raise Stop(f"{path}:\n  " + "\n  ".join(problems))
    return spec


def additions(current: list[str] | None, wanted: list[str]) -> list[str]:
    """The names to add to a team's or key's list. An empty list already allows every model."""
    if not current or ALLOWS_ALL & set(current):
        return []
    return [name for name in wanted if name not in current]


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []
        self.failed = False

    def add(self, what: str, name: str, result: str, failed: bool = False) -> None:
        self.failed = self.failed or failed
        self.rows.append((what, name, result))
        print(f"{what:<6} {name:<28} {result}", flush=True)

    def summary(self, title: str) -> None:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        if not path:
            return
        lines = [f"### {title}", "", "| | Name | Result |", "|---|---|---|"]
        lines += [f"| {what} | `{name}` | {result.replace('|', '/')} |" for what, name, result in self.rows]
        with open(path, "a", encoding="utf-8") as summary:
            summary.write("\n".join(lines) + "\n")


def run(api: Api, spec: dict, apply: bool, test: bool, report: Report) -> None:
    # Everything is read before anything is changed, so a missing team or credential stops the run with LiteLLM as it was.
    try:
        credentials = {c.get("credential_name") for c in api.call("GET", "/credentials").get("credentials", [])}
        deployed = {
            m["model_name"]: (m.get("litellm_params") or {}).get("model", "?")
            for m in api.call("GET", "/model/info").get("data", [])
        }
        teams = api.call("GET", "/team/list")
        teams = teams if isinstance(teams, list) else teams.get("teams", [])
        team = next((t for t in teams if t.get("team_alias") == spec["team"]), None)
        if team is None:
            raise Stop(f"LiteLLM has no team {spec['team']}: create it and its keys with moks-rag scripts/issue-litellm-keys.sh")
        keys = {}
        for alias in spec["keys"]:
            query = urllib.parse.urlencode({"key_alias": alias, "return_full_object": "true"})
            found = api.call("GET", f"/key/list?{query}").get("keys", [])
            keys[alias] = next((k for k in found if k.get("key_alias") == alias and k.get("team_id") == team["team_id"]), None)
    except Failed as error:
        raise Stop(str(error)) from None

    lacking = sorted({m["credential"] for m in spec["models"] if m["name"] not in deployed} - credentials)
    if lacking:
        have = ", ".join(sorted(c for c in credentials if c)) or "none"
        raise Stop(f"LiteLLM has no credential {', '.join(lacking)} (it has: {have}): add it in the Admin UI or fix the file")

    present = []  # the names that exist (or, without --apply, would): only these are allowed for the team and keys
    for model in spec["models"]:
        name, target = model["name"], model["model"]
        if name in deployed:
            note = "" if deployed[name] == target else f" (the file says {target}: change it in the Admin UI if you want that)"
            report.add("model", name, f"exists, kept: {deployed[name]}{note}")
        elif not apply:
            report.add("model", name, f"would be created: {target} with {model['credential']}")
        else:
            body = {
                "model_name": name,
                "litellm_params": {"model": target, "litellm_credential_name": model["credential"]},
                "model_info": {"mode": model["mode"]} if "mode" in model else {},
            }
            try:
                api.call("POST", "/model/new", body)
            except Failed as error:
                report.add("model", name, f"FAILED: {error}", failed=True)
                continue
            report.add("model", name, f"created: {target} with {model['credential']}")
        present.append(name)

    # The team first: LiteLLM refuses a key a model its team may not use.
    lists = [("team", spec["team"], team, "/team/update", {"team_id": team["team_id"]})]
    lists += [("key", alias, key, "/key/update", {"key": (key or {}).get("token")}) for alias, key in keys.items()]
    for what, name, item, path, identity in lists:
        if item is None:
            report.add(what, name, "FAILED: no such key in the team (moks-rag scripts/issue-litellm-keys.sh)", failed=True)
            continue
        new = additions(item.get("models"), present)
        if not new:
            report.add(what, name, "already allows them")
        elif not apply:
            report.add(what, name, f"would add: {', '.join(new)}")
        else:
            try:
                api.call("POST", path, {**identity, "models": [*item["models"], *new]})
            except Failed as error:
                report.add(what, name, f"FAILED: {error}", failed=True)
                continue
            report.add(what, name, f"added: {', '.join(new)}")

    if not test:
        return
    # What LiteLLM serves now: in a preview, only the names it already had.
    served = set(present) if apply else set(deployed)
    for model in spec["models"]:
        name = model["name"]
        if name not in served:
            report.add("test", name, "not tested: LiteLLM does not have it")
        elif model.get("mode", "chat") != "chat":
            report.add("test", name, f"not tested ({model['mode']} costs more): try it from the site")
        else:
            body = {"model": name, "messages": [{"role": "user", "content": "Reply with OK."}], "max_tokens": 64}
            try:
                api.call("POST", "/chat/completions", body, timeout=150)
            except Failed as error:
                report.add("test", name, f"FAILED: {error}", failed=True)
                continue
            report.add("test", name, "answered")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--url", default=os.environ.get("LITELLM_URL") or DEFAULT_URL)
    parser.add_argument("--file", type=Path, default=ROOT / "litellm" / "models.json")
    args = parser.parse_args(argv)
    report = Report()
    try:
        spec = load(args.file)
        if args.check:
            print(f"{args.file.name}: {len(spec['models'])} models, team {spec['team']}, {len(spec['keys'])} keys")
            return 0
        key = os.environ.get("LITELLM_MASTER_KEY", "").strip()
        if not key:
            raise Stop("LITELLM_MASTER_KEY is not set")
        run(Api(args.url, key), spec, args.apply, args.test, report)
    except Stop as error:
        print(f"stopped: {error}", file=sys.stderr)
        report.add("run", "stopped", " ".join(str(error).split()), failed=True)
        report.summary("LiteLLM models: stopped")
        return 2
    if not args.apply:
        print("Preview only: nothing was changed. Run again with --apply.")
    report.summary("LiteLLM models" + ("" if args.apply else " (preview: nothing changed)"))
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
