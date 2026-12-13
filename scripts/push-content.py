#!/usr/bin/env python3
"""Push this site's images and articles to the CMS that serves it, through its API. Nothing is built or restarted.

  JITHENDAR_API_KEY=jk_… scripts/push-content.py [options] [content/blog/a-post.mdx …] [public/images/a/b.svg …]

Only what is named is sent: the articles, the images they use, and image files named on the command line (CI names
the articles and images a push added or changed).

1. Images: each image an article being sent uses (any /images/… path in its file that exists under public/images/),
   and each image file named, is sent with PUT /api/v1/images/<path> when the site does not have it yet or has it with
   other bytes. The site keeps the SHA-256 of each file it was sent (GET /api/v1/images), so files that have not
   changed are not sent again. The site stores a PNG as lossless WebP; articles keep the .png path.
   Documents and media (PDF, MP4, WebM, MP3) are sent the same way. A file larger than 20 MB goes straight to the
   site's storage (R2): POST …?action=start returns a presigned URL, the file is PUT there, POST action=complete has the
   site check its size, SHA-256 and type before it replaces the file at that path.
2. Articles: each article file named on the command line (content/{blog,news,projects}/<slug>.mdx) is sent with
   PUT /api/v1/posts/by-path/<collection>/<slug>.mdx. A new slug goes to the editorial calendar (source git): the CMS
   adds images where it has none and checks it (fact check, rules, image audit); it becomes a DRAFT in Admin → Posts
   once it is ready for review, whatever the file's status says. A post that is still a draft or in review is updated
   from the file (and checked again). A published, scheduled or archived post is left alone, unless --update-live is
   given (CI does on every push, KAN-46): then its content is updated from the file and readers see it at once (the
   CMS clears Cloudflare's copy); its status and publication date never change. The CMS refuses a live update while the
   file still has a blank such as [YOUR NUMBER] or [ASK JITHENDAR: …], and keeps the post's cover when the file has no
   featuredImage (moks-cms D-200). Nothing is ever published from here.

Images go first, because the site refuses an article whose image it does not have. An article that names a related
post which is sent in the same run is tried again after the others. Articles that name each other (A relates to B and
B to A) are each created without those related posts first, then sent whole, so they end up linked both ways.

The key (Admin → API keys, created by an admin) needs the scope images:write, and posts:write for --update-live
(posts:draft is enough without it). A posts:draft key cannot publish, schedule, delete or change a live post; a
posts:write key can change live posts but still cannot publish a draft from a file. With --update-live, a live post
the site did not update (a posts:draft key, a post in the trash) is reported as refused, so the run fails and says why.

Options:
  --site URL         the site (default: https://<host in site.json>)
  --images-dir DIR   default public/images
  --no-images        send articles only
  --all-posts        send every article file under content/ (and the images they use), not only the ones named
  --create-only      create new drafts but never change an existing post
  --update-live      also update published, scheduled and archived posts from their files (key scope posts:write)
  --dry-run          say what would be sent; send nothing (the image comparison still asks the site)
  --summary FILE     also write the report there as Markdown (default: $GITHUB_STEP_SUMMARY when set)

Exit status: 0 everything sent or already there, 1 at least one file was refused, 2 it could not start (no key, no
site, the site has no such API). Python 3.9 or later, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLLECTIONS = ("blog", "news", "projects")
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".svg", ".pdf", ".mp4", ".webm", ".mp3"}
# Larger files skip the site (Cloudflare's request limit, the pod's memory) and go straight to R2.
DIRECT_MAX_BYTES = 20 * 1024 * 1024
UPLOAD_TIMEOUT = 600
IMAGE_REF = re.compile(r"/images/[^\s\"'`()<>\[\]{},]+")
RELATED_MISSING = re.compile(r'^related: ".*" does not exist')
TIMEOUT = 60
MAX_TRIES = 6


class Stop(Exception):
    """The run cannot go on (exit status 2)."""


class Api:
    def __init__(self, site: str, key: str, sleep=time.sleep):
        self.site = site.rstrip("/")
        self.key = key
        self.sleep = sleep

    def call(self, method: str, path: str, body: bytes | None = None, content_type: str | None = None) -> tuple[int, dict]:
        """One request, repeated while the site says "slow down" (429) or is briefly unavailable. Returns (status, JSON)."""
        headers = {"Authorization": f"Bearer {self.key}", "Accept": "application/json", "User-Agent": "push-content"}
        if content_type:
            headers["Content-Type"] = content_type
        last = "no answer"
        for attempt in range(1, MAX_TRIES + 1):
            request = urllib.request.Request(self.site + path, data=body, method=method, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                    return response.status, _json(response.read())
            except urllib.error.HTTPError as error:
                payload = _json(error.read())
                if error.code == 429 and attempt < MAX_TRIES:
                    # 120 requests a minute per key: wait as long as the site asks, then carry on.
                    self.sleep(min(float(error.headers.get("Retry-After") or 60), 90))
                    continue
                if error.code in (502, 503, 504) and attempt < MAX_TRIES:
                    last = f"HTTP {error.code}"
                    self.sleep(min(2**attempt, 30))
                    continue
                return error.code, payload
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                last = str(getattr(error, "reason", error))
                if attempt < MAX_TRIES:
                    self.sleep(min(2**attempt, 30))
        raise Stop(f"{self.site} did not answer {method} {path}: {last}")


    def upload(self, url: str, headers: dict[str, str], file: Path, size: int) -> int:
        """PUT a file to a presigned URL (no API key: the signature is the permission), streamed from disk."""
        last = "no answer"
        for attempt in range(1, 4):
            with file.open("rb") as body:
                request = urllib.request.Request(url, data=body, method="PUT", headers={**headers, "Content-Length": str(size)})
                try:
                    with urllib.request.urlopen(request, timeout=UPLOAD_TIMEOUT) as response:
                        return response.status
                except urllib.error.HTTPError as error:
                    if error.code < 500 or attempt == 3:
                        return error.code
                    last = f"HTTP {error.code}"
                except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                    last = str(getattr(error, "reason", error))
            self.sleep(min(2**attempt, 30))
        raise Stop(f"the upload to storage did not finish: {last}")


def _json(raw: bytes) -> dict:
    try:
        value = json.loads(raw.decode("utf-8")) if raw else {}
    except (ValueError, UnicodeDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def reason_of(status: int, payload: dict) -> str:
    error = payload.get("error") if isinstance(payload.get("error"), dict) else {}
    parts = [str(error.get("message") or f"HTTP {status}")] + [str(i) for i in (error.get("issues") or [])]
    return " · ".join(parts) if status != 404 else f"HTTP 404 ({parts[0]})"


# --- Images ------------------------------------------------------------------------------------


def wanted_images(directory: Path, articles: list[Path], named: list[Path]) -> tuple[dict[str, Path], list[str]]:
    """{"/images/a/b.png": file} for the images the articles use and the image files named, and the named files that are
    not images (reported, never sent). A path an article names that is not under `directory` is left to the site."""
    found: dict[str, Path] = {}
    other: list[str] = []
    root = directory.resolve()
    for article in articles:
        if not article.is_file():
            continue
        for ref in IMAGE_REF.findall(article.read_text(encoding="utf-8")):
            file = root / urllib.parse.unquote(ref.rstrip(".:;!?'\"")[len("/images/"):])
            if file.suffix.lower() in IMAGE_TYPES and file.is_file() and file.resolve().is_relative_to(root):
                found["/images/" + file.resolve().relative_to(root).as_posix()] = file
    for file in named:
        resolved = file.resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            continue
        relative = resolved.relative_to(root).as_posix()
        if any(part.startswith(".") for part in relative.split("/")):
            continue
        if file.suffix.lower() in IMAGE_TYPES:
            found["/images/" + relative] = file
        else:
            other.append(relative)
    return dict(sorted(found.items())), other


def stored_images(api: Api) -> dict[str, str]:
    """{path: SHA-256 of the file the site was sent} for every image the site has."""
    stored: dict[str, str] = {}
    offset = 0
    while True:
        status, payload = api.call("GET", f"/api/v1/images?limit=1000&offset={offset}")
        if status == 404:
            raise Stop(f"{api.site} has no /api/v1/images: it runs a moks-cms release from before site images were stored in R2")
        if status != 200:
            raise Stop(f"{api.site} refused to list its images: {reason_of(status, payload)}")
        page = payload.get("data") or []
        for row in page:
            stored[row["path"]] = row["sha256"]
        if len(page) < 1000:
            return stored
        offset += 1000


def file_sha256(file: Path) -> str:
    digest = hashlib.sha256()
    with file.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def send_direct(api: Api, path: str, file: Path, size: int, digest: str) -> tuple[int, dict]:
    """start → PUT to the presigned URL → complete. Returns what complete (or the step that failed) answered."""
    endpoint = "/api/v1" + urllib.parse.quote(path)
    status, payload = api.call("POST", endpoint, json.dumps({"action": "start", "size": size, "sha256": digest}).encode(), "application/json")
    if status != 200:
        return status, payload
    intent = payload.get("data") or {}
    put = api.upload(intent["uploadUrl"], intent.get("headers") or {}, file, size)
    if put not in (200, 201):
        return put, {"error": {"message": f"the storage refused the upload (HTTP {put})"}}
    return api.call("POST", endpoint, json.dumps({"action": "complete", "upload": intent["upload"], "size": size, "sha256": digest}).encode(), "application/json")


def push_images(api: Api, directory: Path, articles: list[Path], named: list[Path], dry_run: bool) -> dict:
    files, other = wanted_images(directory, articles, named)
    stored = stored_images(api) if files else {}
    report = {"created": [], "replaced": [], "unchanged": 0, "failed": [], "not_images": other}
    for path, file in files.items():
        size = file.stat().st_size
        digest = file_sha256(file)
        if stored.get(path) == digest:
            report["unchanged"] += 1
            continue
        kind = "replaced" if path in stored else "created"
        if dry_run:
            report[kind].append(path)
            continue
        if size > DIRECT_MAX_BYTES:
            status, payload = send_direct(api, path, file, size, digest)
        else:
            status, payload = api.call("PUT", "/api/v1" + urllib.parse.quote(path), file.read_bytes(), "application/octet-stream")
        if status == 200:
            result = payload.get("data") or {}
            if result.get("unchanged"):
                report["unchanged"] += 1
            else:
                report["created" if result.get("created") else "replaced"].append(path)
        else:
            report["failed"].append((path, reason_of(status, payload)))
    return report


# --- Articles ----------------------------------------------------------------------------------


def post_target(file: Path) -> tuple[str, str] | None:
    """(collection, slug) of content/<collection>/<slug>.mdx, or None for anything else (pages, authors, other files)."""
    parts = file.parts
    if len(parts) >= 3 and parts[-3] == "content" and parts[-2] in COLLECTIONS and file.suffix == ".mdx":
        return parts[-2], file.stem
    return None


def push_posts(api: Api, files: list[Path], create_only: bool, dry_run: bool, update_live: bool = False) -> dict:
    report = {"results": [], "failed": [], "not_articles": []}
    pending: list[tuple[Path, str, str]] = []
    for file in files:
        target = post_target(file)
        if target is None:
            report["not_articles"].append(str(file))
        elif not file.is_file():
            report["failed"].append((str(file), "the file does not exist"))
        else:
            pending.append((file, *target))
    if dry_run:
        report["results"] = [(f"/{collection}/{slug}", "would send", "") for _, collection, slug in pending]
        return report

    query = "?mode=create" if create_only else "?live=1" if update_live else ""
    # A post this run created or updated without some related posts is sent whole once they exist.
    whole = "?live=1" if update_live and not create_only else ""

    def send(collection: str, slug: str, body: bytes, mode: str) -> tuple[int, dict]:
        status, payload = api.call("PUT", f"/api/v1/posts/by-path/{collection}/{slug}.mdx{mode}", body, "text/markdown; charset=utf-8")
        if status == 404 and not payload:
            raise Stop(f"{api.site} has no /api/v1/posts/by-path: it runs a moks-cms release from before articles could be sent as files")
        return status, payload

    def answered(collection: str, slug: str, payload: dict, note: str = "") -> None:
        result = payload.get("data") or {}
        action = result.get("action", "?")
        admin = result.get("admin") or ""
        # A new article goes to the editorial calendar first (moks-cms D-199): images, then checks, then a draft.
        calendar = result.get("calendar") or {}
        if calendar.get("state"):
            action = f"{action} → calendar ({str(calendar['state']).replace('_', ' ')})"
            admin = calendar.get("admin") or admin
        url = result.get("url") or f"/{collection}/{slug}"
        if update_live and result.get("action") == "skipped":
            # Asked to update it and it was not: a key without posts:write, or a post in the trash. Say so and fail.
            report["failed"].append((str(file_of[(collection, slug)]), f"{url} was not updated: {result.get('reason') or 'skipped'}"))
            return
        if result.get("action") in ("updated", "unchanged") and result.get("status") not in (None, "draft", "review"):
            action = f"{action} (live, {result['status']})"
        report["results"].append((url, action, note or result.get("reason") or admin))

    file_of = {(collection, slug): file for file, collection, slug in pending}
    # Round after round while an article's related post is created later in the run.
    waiting: list[tuple[Path, str, str, int, dict]] = []
    while pending:
        progress = False
        waiting = []
        for file, collection, slug in pending:
            status, payload = send(collection, slug, file.read_bytes(), query)
            if status == 200:
                answered(collection, slug, payload)
                progress = True
            elif status == 400 and related_missing(payload):
                waiting.append((file, collection, slug, status, payload))
            else:
                report["failed"].append((str(file), reason_of(status, payload)))
        pending = [(file, collection, slug) for file, collection, slug, _, _ in waiting]
        if not progress:
            break

    # The rest name each other (A relates to B, B to A), so none can go first. Create (or update) each without the
    # related posts that are still waiting, then send the whole file again once they all exist.
    waiting_refs = {f"{collection}/{slug}" for _, collection, slug in pending}
    linked: list[tuple[Path, str, str, str]] = []
    for file, collection, slug, status, payload in waiting:
        text = file.read_text(encoding="utf-8")
        without = drop_related(text, waiting_refs - {f"{collection}/{slug}"})
        if without == text:
            report["failed"].append((str(file), reason_of(status, payload)))
            continue
        status, payload = send(collection, slug, without.encode("utf-8"), query)
        if status == 200 and (payload.get("data") or {}).get("action") in ("created", "updated"):
            linked.append((file, collection, slug, payload["data"]["action"]))
        elif status == 200:
            answered(collection, slug, payload)
        else:
            report["failed"].append((str(file), reason_of(status, payload)))
    for file, collection, slug, first in linked:
        status, payload = send(collection, slug, file.read_bytes(), whole if first == "updated" else "")
        if status == 200:
            answered(collection, slug, {"data": {**(payload.get("data") or {}), "action": first}}, f"{first} first without the related posts that name it back, then sent whole")
        else:
            report["failed"].append((str(file), f"{first} without its related posts, then refused: " + reason_of(status, payload)))
    return report


def related_missing(payload: dict) -> bool:
    error = payload.get("error")
    issues = error.get("issues") or [] if isinstance(error, dict) else []
    return any(RELATED_MISSING.match(str(i)) for i in issues)


def drop_related(text: str, refs: set[str]) -> str:
    """The article with these refs taken out of `related:` in its front matter (a [a, b] list or one "- a" per line)."""
    match = re.match(r"---\r?\n(.*?\r?\n)---", text, re.S)
    if not match or not refs:
        return text
    lines = match[1].splitlines(keepends=True)
    out: list[str] = []
    i = 0
    while i < len(lines):
        head = re.match(r"related:[ \t]*(.*?)\s*$", lines[i])
        if not head:
            out.append(lines[i])
            i += 1
            continue
        i += 1
        flow = head[1].startswith("[")
        if flow:
            items = [s.strip().strip("'\"") for s in head[1].strip("[]").split(",") if s.strip()]
        else:
            items = []
            while i < len(lines) and re.match(r"\s+-\s", lines[i]):
                items.append(lines[i].split("-", 1)[1].strip().strip("'\""))
                i += 1
        kept = [item for item in items if item not in refs]
        if kept and flow:
            out.append(f"related: [{', '.join(kept)}]\n")
        elif kept:
            out.append("related:\n" + "".join(f"  - {item}\n" for item in kept))
    return text[: match.start(1)] + "".join(out) + text[match.end(1) :]


# --- Report ------------------------------------------------------------------------------------


def render(site: str, images: dict | None, posts: dict | None, dry_run: bool) -> tuple[str, bool]:
    lines = [f"### Content pushed to {site}" + (" (dry run: nothing was sent)" if dry_run else ""), ""]
    failed = False
    if images is not None:
        would = "would be " if dry_run else ""
        lines.append(f"**Images:** {len(images['created'])} {would}new, {len(images['replaced'])} {would}replaced, {images['unchanged']} unchanged, {len(images['failed'])} refused.")
        for label, key in (("New", "created"), ("Replaced", "replaced")):
            if images[key]:
                shown = images[key][:20]
                lines.append(f"- {label}: " + ", ".join(f"`{p}`" for p in shown) + (f" and {len(images[key]) - len(shown)} more" if len(images[key]) > len(shown) else ""))
        for path, why in images["failed"]:
            lines.append(f"- Refused `{path}`: {why}")
        if images["not_images"]:
            lines.append(f"- Not sent (not an image type): {', '.join(f'`{p}`' for p in images['not_images'][:10])}")
        failed = failed or bool(images["failed"])
        lines.append("")
    if posts is not None:
        lines.append(f"**Articles:** {len(posts['results'])} answered, {len(posts['failed'])} refused.")
        if posts["results"]:
            lines += ["", "| Article | Result | Note |", "|---|---|---|"]
            lines += [f"| `{url}` | {action} | {note} |" for url, action, note in posts["results"]]
        for file, why in posts["failed"]:
            lines.append(f"- Refused `{file}`: {why}")
        if posts["not_articles"]:
            lines.append(f"- Not sent (only content/{{{','.join(COLLECTIONS)}}}/*.mdx are articles; pages and authors are edited in the admin): {', '.join(f'`{p}`' for p in posts['not_articles'])}")
        failed = failed or bool(posts["failed"])
        lines.append("")
    return "\n".join(lines), failed


def default_site() -> str:
    try:
        host = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))["host"]
    except (OSError, ValueError, KeyError) as error:
        raise Stop(f"--site was not given and site.json has no host: {error}") from error
    return f"https://{host}"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Push this site's images and articles to the CMS through its API.", epilog="See the top of this file for the rules.")
    parser.add_argument("--site")
    parser.add_argument("--images-dir", default=str(ROOT / "public" / "images"))
    parser.add_argument("--no-images", action="store_true")
    parser.add_argument("--all-posts", action="store_true")
    parser.add_argument("--create-only", action="store_true")
    parser.add_argument("--update-live", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY"))
    parser.add_argument("posts", nargs="*", type=Path, metavar="file", help="article (content/<collection>/<slug>.mdx) or image (public/images/…)")
    args = parser.parse_args(argv)
    try:
        site = (args.site or default_site()).rstrip("/")
        url = urllib.parse.urlsplit(site)
        if url.scheme != "https" and not (url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost")):
            raise Stop(f"{site}: the key is only ever sent over https")
        key = os.environ.get("JITHENDAR_API_KEY", "").strip()
        if not key:
            raise Stop("JITHENDAR_API_KEY is not set (Admin → API keys: scopes images:write and posts:write, or posts:draft without --update-live)")
        api = Api(site, key)
        images_dir = Path(args.images_dir)
        named_images = [f for f in args.posts if f.resolve().is_relative_to(images_dir.resolve())]
        files = [f for f in args.posts if f not in named_images]
        if args.all_posts:
            files += [f for c in COLLECTIONS for f in sorted((ROOT / "content" / c).glob("*.mdx"))]
        images = None if args.no_images else push_images(api, images_dir, files, named_images, args.dry_run)
        posts = push_posts(api, files, args.create_only, args.dry_run, args.update_live) if files else None
    except Stop as stop:
        print(f"push-content: {stop}", file=sys.stderr)
        return 2
    text, failed = render(site, images, posts, args.dry_run)
    print(text)
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as out:
            out.write(text + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
