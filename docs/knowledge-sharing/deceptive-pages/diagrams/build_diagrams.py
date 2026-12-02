#!/usr/bin/env python3
"""Figures for content/blog/deceptive-pages-safe-browsing-postmortem-jithendar-com.mdx (2 December 2026).

    python3 docs/knowledge-sharing/deceptive-pages/diagrams/build_diagrams.py   # writes the .drawio files
    bash docs/knowledge-sharing/deceptive-pages/diagrams/export.sh              # draw.io CLI → public/images/deceptive-pages/

If you edit a .drawio file by hand, run only export.sh afterwards. Running this script overwrites the edits.

Every date, time and number comes from ../evidence (Search Console, the Safe Browsing lookup, curl from outside,
the edge chart's git history). Times are UTC.
"""
import sys
from datetime import datetime
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_model import ARROWS, FONT, TEXT, Diagram  # noqa: E402

ARROWS["next"] = ("#475569", 1.5, None, "Next step")
ARROWS["fixes"] = ("#0f766e", 1.5, "8 4", "Addressed by")
ARROWS["fix"] = ("#0f766e", 1.5, "8 4", "What I change")

HERE = Path(__file__).resolve().parent
RED, RED_FILL, AMBER, AMBER_FILL, BLUE, BLUE_FILL = "#b91c1c", "#fecaca", "#b45309", "#fde68a", "#1d4ed8", "#bfdbfe"
GREY, GREY_FILL, GREEN, GREEN_FILL = "#64748b", "#e2e8f0", "#047857", "#bbf7d0"
COLS, COL_W = (20, 258, 496, 734), 206


# 1. Before and after (cover) ------------------------------------------------------------------------
def before_after():
    d = Diagram("deceptive-pages-before-after", 960, 640,
                "Why Google called jithendar.com deceptive, and what changed on 2 December 2026")
    x1, x2, x3, x4 = COLS
    h = 96

    d.zone("z1", "Before: until 2 December, 04:30 UTC", 10, 46, 940, 196, tone="risk")
    y = 80
    d.node("a1", "client", x1, y, COL_W, h, "Anyone", "a reader, a bot, or", "Google's Safe Browsing", align="left")
    d.node("b1", "network", x2, y, COL_W, h, "Cloudflare proxy", "TLS and cache only:", "every request goes on",
           align="left")
    d.node("c1", "compute", x3, y, COL_W, h, "Istio gateway", "routes each path to its",
           "tool, no sign-in of its own", align="left")
    d.node("d1", "service", x4, y, COL_W, h, "Six sign-in pages", "Argo CD, Kiali, Open WebUI,",
           "LiteLLM, Qdrant, Docling", "Playground: 200 to anyone", align="left")
    d.marker(1, x4 + COL_W - 4, y + 4)
    d.text("n1", 24, y + h + 16, 912, 36,
           "<b>A well-known product's sign-in page, on a domain that is not the product's.</b> "
           "To Safe Browsing that is what phishing looks like, so it listed the site as deceptive.", color=RED)

    d.zone("z2", "After: Cloudflare Access in front of 13 paths", 10, 256, 940, 196, tone="cluster")
    y = 290
    d.node("a2", "client", x1, y, COL_W, h, "Anyone", "a reader, a bot, or", "Google's Safe Browsing", align="left")
    d.node("b2", "security", x2, y, COL_W, h, "Cloudflare Access", "asks for an emailed code;",
           "only my address gets one", align="left")
    d.node("c2", "compute", x3, y, COL_W, h, "Istio gateway", "refuses requests with no",
           "Access token (next step)", align="left")
    d.node("d2", "service", x4, y, COL_W, h, "The same tools", "their own login comes",
           "second, after Access", align="left")
    d.text("n2", 24, y + h + 16, 912, 36,
           "/argocd  /kiali  /chat  /llm  /qdrant  /rag/playground  /docling  /prometheus  /loki  /postgres  /redis  "
           "/ui  /v1: Cloudflare's own login page answers first, on Cloudflare's domain.", color=BLUE)

    d.zone("z3", "Everything else: unchanged, no email code", 10, 466, 940, 128)
    y = 500
    d.node("a3", "client", x1, y, COL_W, 74, "Readers and Googlebot", "the blog, as before", align="left")
    d.node("b3", "network", x2, y, COL_W, 74, "Cloudflare proxy", "no email code here", align="left")
    d.node("c3", "service", x3, y, 444, 74, "jithendar.com",
           "articles, /news, /login for site accounts, /rag/docs, sitemap", align="left")

    for row in ("1", "2"):
        for a, b in (("a", "b"), ("b", "c"), ("c", "d")):
            d.edge(a + row, b + row, kind="sync", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("a3", "b3", kind="sync", exit=(1, 0.5), entry=(0, 0.5))
    d.edge("b3", "c3", kind="sync", exit=(1, 0.5), entry=(0, 0.5))
    d.legend(606, labels={"client": "Visitors", "network": "Cloudflare", "security": "Cloudflare Access",
                          "compute": "My cluster's edge", "service": "Pages served"}, failure=True)
    return d


# 2. How the page looks to Safe Browsing ------------------------------------------------------------
def why():
    d = Diagram("deceptive-pages-why", 960, 470, "How a self-hosted sign-in page looks to Google Safe Browsing")
    x1, x2, x3, x4 = COLS
    y, h = 52, 118
    d.node("p1", "service", x1, y, COL_W, h, "A page on my domain", "jithendar.com/llm/ui/login",
           "LiteLLM's Admin UI,", "the real thing", align="left")
    d.node("p2", "client", x2, y, COL_W, h, "What anyone sees", "the LiteLLM name and logo,",
           "a username and password,", "on a domain LiteLLM", "does not own", align="left")
    d.node("p3", "external", x3, y, COL_W, h, "Google's definition", "\"look and feel, like a",
           "trusted entity\" and ask", "for \"sharing a password\"", align="left")
    d.node("p4", "external", x4, y, COL_W, h, "Safe Browsing list", "jithendar.com: some pages",
           "unsafe, social engineering", "www.jithendar.com: clean", align="left")
    d.marker(1, x4 + COL_W - 4, y + 4)
    for a, b in (("p1", "p2"), ("p2", "p3"), ("p3", "p4")):
        d.edge(a, b, kind="next", exit=(1, 0.5), entry=(0, 0.5))

    y2 = 236
    d.node("effects", "external", 496, y2, 444, 112, "What the listing does",
           "Chrome: \"Deceptive site ahead\" before the page opens",
           "Search: a warning label, or the pages ranked lower",
           "Search Console: \"Deceptive pages\", sample URLs N/A",
           "Email: none this time", align="left")
    d.node("me", "ops", 20, y2, 420, 112, "What I can do",
           "find what it matched, hide or remove it,",
           "then Request review in Search Console;",
           "Google: \"from a few days to a few weeks\"",
           "the same review a real phishing kit gets", align="left")
    d.edge("p4", "effects", kind="next", exit=(0.5, 1), entry=((x4 + COL_W / 2 - 496) / 444, 0))
    d.edge("effects", "me", kind="next", exit=(0, 0.5), entry=(1, 0.5))
    d.edge("me", "p1", "hide the page", kind="fix", exit=((x1 + COL_W / 2 - 20) / 420, 0), entry=(0.5, 1))

    d.text("note", 20, 368, 920, 54,
           "<b>The page is genuine, and that does not help.</b> From outside, my own LiteLLM login and a copy built "
           "to steal passwords look the same: the product's name, its form, someone else's domain. Google gave no "
           "sample URLs, and says that \"does not mean that no pages are affected, only that we could not generate "
           "samples\".", color=TEXT)
    d.legend(432, labels={"service": "My page", "client": "What a visitor sees", "external": "Google",
                          "ops": "Me"}, failure=True)
    return d


# 3. Timeline ------------------------------------------------------------------------------------------
X0, PXD = 210, 29.5                  # 8 Nov 00:00 at x=210, 29.5 px per day → 3 Dec 00:00 at x=947.5
START = datetime(2026, 11, 8)
END = "2026-12-02 04:30"             # Access live


def dx(when):
    t = datetime.strptime(when, "%Y-%m-%d %H:%M")
    return round(X0 + (t - START).total_seconds() / 86400 * PXD)


LANES = [  # label, segments: (from, to, fill, stroke)
    ("Argo CD", [("2026-11-08 13:37", END, RED_FILL, RED)]),
    ("Kiali", [("2026-11-08 13:37", END, RED_FILL, RED)]),
    ("Grafana login", [("2026-11-08 13:37", "2026-11-24 10:37", RED_FILL, RED),
                       ("2026-11-24 10:37", END, GREY_FILL, GREY)]),
    ("Open WebUI", [("2026-11-26 08:33", END, RED_FILL, RED)]),
    ("Qdrant UI", [("2026-11-26 14:59", END, RED_FILL, RED)]),
    ("LiteLLM", [("2026-11-28 10:57", END, RED_FILL, RED)]),
    ("Docling Playground", [("2026-11-29 04:07", END, RED_FILL, RED)]),
    ("Cloudflare Access", [("2026-11-12 02:41", END, AMBER_FILL, AMBER),
                           (END, "2026-12-02 23:59", GREEN_FILL, GREEN)]),
]

EVENTS = [  # time on 2 December, text (the article's timeline table repeats these)
    ("03:28", "Search Console: \"Deceptive pages\", sample URLs N/A. No email about it."),
    ("03:29", "Six sign-in pages answer 200 to anyone. Safe Browsing: some pages unsafe, social engineering; www clean."),
    ("03:31", "Nothing injected, no spam pages, no open redirect. Access is in the edge chart since 12 Nov, switched off."),
    ("03:42", "k8s-deployments #88: /chat and /rag/playground into the Access list, and a test (merged 03:48)."),
    ("03:50", "#88 on contabo-k3s: no change for visitors yet, Access is still off."),
    ("04:10", "Zero Trust: One-time PIN as the only login method; then a service token for CI."),
    ("04:30", "Access application saved: every admin path redirects to Cloudflare's login. The blog is unchanged."),
    ("12:21", "www.jithendar.com answers 522: its DNS record still points at the old Hetzner server."),
    ("12:27", "www record replaced: 308 to jithendar.com again."),
]


def timeline():
    d = Diagram("deceptive-pages-timeline", 980, 830,
                "Public sign-in pages on jithendar.com, 8 November to 2 December 2026")
    y, lane_h, gap = 50, 40, 6
    end_x = dx("2026-12-02 23:59")
    notes = {"Grafana login": ("2026-11-24 10:37", "behind the human check from 24 Nov", GREY),
             "Cloudflare Access": ("2026-11-12 02:41", "built 12 Nov, switched off: nothing in front", AMBER)}
    for i, (label, segments) in enumerate(LANES):
        ly = y + i * (lane_h + gap)
        d.rect(f"lane{i}", X0 - 6, ly, end_x - X0 + 12, lane_h, "#f8fafc", "#e2e8f0")
        d.text(f"lane{i}-t", 20, ly + 12, 180, 16, f"<b>{escape(label)}</b>", color=TEXT)
        for j, (a, b, fill, stroke) in enumerate(segments):
            d.rect(f"seg{i}-{j}", dx(a), ly + 7, max(dx(b) - dx(a), 3), 12, fill, stroke)
        if label in notes:
            at, text, colour = notes[label]
            d.text(f"note{i}", dx(at) + 4, ly + 22, min(330, end_x - dx(at) - 8), 14, escape(text), size=11, color=colour)

    yaxis = y + len(LANES) * (lane_h + gap) + 16
    d.rect("axis", X0, yaxis, end_x - X0, 2, GREY)
    for day in range(0, 25, 2):
        t = datetime(2026, 11, 8 + day) if 8 + day <= 30 else datetime(2026, 12, 8 + day - 30)
        x = round(X0 + day * PXD)
        d.rect(f"tick{day}", x - 1, yaxis - 4, 2, 10, GREY)
        d.text(f"tick{day}-t", x - 24, yaxis + 8, 48, 16, f"{t.day} {t.strftime('%b')}", size=11, align="center")
    xs = dx("2026-12-02 03:28")
    d.rect("seen", xs - 1, y - 6, 2, yaxis - y + 6, RED)
    d.text("seen-t", xs - 250, yaxis + 26, 244, 30, "<b>2 Dec 03:28: I see \"Deceptive pages\"</b><br>in Search Console",
           size=11, color=RED, align="right")
    kx, ky = 20, yaxis + 30
    for i, (fill, stroke, text) in enumerate(((RED_FILL, RED, "sign-in page public"),
                                               (GREY_FILL, GREY, "behind the human check"),
                                               (AMBER_FILL, AMBER, "Access built, off"),
                                               (GREEN_FILL, GREEN, "Access on"))):
        d.rect(f"key{i}", kx, ky + 3, 22, 10, fill, stroke)
        d.text(f"key{i}-t", kx + 28, ky, 160, 16, escape(text), size=11)
        kx += 28 + len(text) * 6.2 + 18

    yl = yaxis + 70
    d.text("list-h", 20, yl, 600, 18, "<b>2 December 2026 (UTC)</b>", color=TEXT)
    yl += 26
    for n, (at, text) in enumerate(EVENTS, 1):
        fill = GREEN if n in (7, 9) else (RED if n in (1, 8) else BLUE)
        style = "ellipse;" + d.style(html=1, fillColor=fill, strokeColor="#ffffff", strokeWidth=2,
                                     fontColor="#ffffff", fontStyle=1, fontFamily=FONT, fontSize=11,
                                     align="center", verticalAlign="middle")
        d._add(f"ev{n}", str(n), style, 20, yl - 2, 22, 22)
        d.text(f"ev{n}-t", 52, yl, 900, 18, f"<b>{at}</b>  {escape(text)}", color=TEXT)
        yl += 26
    d.text("history", 20, yl + 10, 940, 36,
           "<b>Not the first time:</b> on 1 September 2023 Google flagged \"social engineering content\" on this domain "
           "(sample URL: the home page) and cleared it on 9 September. On 12 February 2026 another security review "
           "passed.", color=TEXT)
    return d


# 4. Causes and follow-ups --------------------------------------------------------------------------
CAUSES = [
    ("c1", "Sign-in pages on the site's host", "Argo CD, Kiali, Open WebUI, LiteLLM, Qdrant",
     "and my Playground, all under jithendar.com"),
    ("c2", "Access built, never switched on", "in the edge chart since 12 November, waiting",
     "for a Cloudflare application I never made"),
    ("c3", "New tools came without a check", "four new sign-in pages in four days; two",
     "were missing from the Access list"),
    ("c4", "Nothing told me", "no email this time; the issue sat in",
     "Search Console until I looked"),
    ("c5", "www left behind in the move", "its record still pointed at the old server:",
     "522 for anyone who typed www"),
]
FIXES = [
    ("f1", "Cloudflare Access in front", "13 paths, an emailed code, only my address",
     "(live 2 December, 04:30 UTC)"),
    ("f2", "The gateway checks the token", "requests that go around Cloudflare get 403",
     "(two variables and one apply: open)"),
    ("f3", "A test for every route", "k8s-deployments #88: behind Access, or listed",
     "as public with a reason (done)"),
    ("f4", "Check the status myself", "Search Console's issues, plus the Safe",
     "Browsing lookup in a scheduled job (not built)"),
    ("f5", "www fixed at Cloudflare", "308 to jithendar.com again",
     "(done 2 December, 12:27 UTC)"),
]


def followups():
    d = Diagram("deceptive-pages-followups", 960, 640, "What let it happen, and what I changed")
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
    """Node ids never start with e+digit: edges are numbered e0, e1, ... and would collide."""
    for build in (before_after, why, timeline, followups):
        d = build()
        (HERE / f"{d.name}.drawio").write_text(d.xml())
        print("wrote", d.name)


if __name__ == "__main__":
    main()
