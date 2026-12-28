"""Read-only: does every link of docs/publications.json open? (workflow "Facebook box probe", video = pub-links)"""
import json, re, urllib.parse, urllib.request
from pathlib import Path
Path("shots").mkdir(exist_ok=True); Path("shots/x").write_text("x"); bad = 0
import os
for p in [x for x in json.loads(Path("docs/publications.json").read_text())["items"] if x["checked"] >= (os.environ.get("WORDS") or "0")]:   # words = only entries checked since that day
    for u in [p["url"], *([p["url_km"]] if p.get("url_km") else []), *(p.get("files") or {}).values()]:
        q = urllib.parse.quote(u, safe=":/?&=%#")
        try:
            r = urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "Mozilla/5.0 (compatible; TapromPublications/0.1; +https://taprom.com)", "Accept": "*/*"}), timeout=60)
            b = r.read(200000); t = b.decode("utf-8", "replace"); w = [x for x in re.findall(r"[A-Za-z]{5,}", p["title"])[:6]]
            ok = b[:4] == b"%PDF" if u.endswith(".pdf") else r.status == 200; print("LINK", "OK " if ok else "BAD", r.status, r.headers.get("Content-Type", "")[:20], sum(x.lower() in t.lower() for x in w), "/", len(w), p["id"], q[:110], flush=True); bad += not ok
        except Exception as e:
            if p.get("doi") and u == p["url"]:                  # many journals refuse robots: ask the DOI register for the title instead
                try:
                    c = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + p["doi"], headers={"User-Agent": "TapromPublications/0.2 (+https://taprom.com)"}), timeout=60).read())["message"]
                    n = lambda x: re.sub(r"<[^>]+>|\W", "", x).lower(); same = n(c["title"][0])[:40] == n(p["title"])[:40]
                    print("LINK", "DOI" if same else "BAD", p["id"], "register:", c["title"][0][:80], flush=True); bad += not same; continue
                except Exception as e2: e = e2
            bad += 1; print("LINK BAD", p["id"], q[:120], repr(e)[:90], flush=True)
print("LINK RESULT", bad, "bad")

# the live page, with the site's real Khmer fonts; "editor" is only pretended inside this browser (the server still refuses: 403 below)
import urllib.error
S = "https://taprom.com"
def code(u, h={}):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", **h}), timeout=40); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, b""
print("LIVE page same as repository", code(S + "/publications/")[1].strip() == Path("docs/publications/index.html").read_bytes().strip())
print("LIVE list same as repository", code(S + "/publications.json")[1].strip() == Path("docs/publications.json").read_bytes().strip())
print("LIVE ask has the tab", b'href="/publications/"' in code(S + "/ask/")[1], "| /api/pubs without sign-in:", code(S + "/api/pubs")[0])
import difflib
a, b = Path("docs/publications/index.html").read_text().strip().splitlines(), code(S + "/publications/")[1].decode().strip().splitlines()
for d in [x for x in difflib.unified_diff(a, b, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")][:6]: print("LIVE DIFF", d[:220])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    g = b.new_page(viewport={"width": 390, "height": 844}); g.goto(S + "/publications/"); g.wait_for_timeout(3000)
    print("LIVE signed out: entries", g.locator("article").count(), "|", g.inner_text("main")[:80].replace("\n", " "))
    for w, h in ((360, 800), (820, 1180), (1440, 900)):
        c = b.new_context(viewport={"width": w, "height": h}); g = c.new_page(); g.add_init_script("localStorage.setItem('kan_session','x')")
        g.route("**/api/me", lambda r: r.fulfill(json={"user": {"editor": True}})); g.route("**/api/pubs", lambda r: r.fulfill(json={"marks": []}))
        g.goto(S + "/publications/"); g.wait_for_timeout(4000)
        print("LIVE", w, "entries", g.locator("article").count(), "wide", g.evaluate("document.documentElement.scrollWidth"), "switch right edge", g.evaluate("Math.round(document.querySelector('.lng').getBoundingClientRect().right)"), "Khmer font", g.evaluate("document.fonts.check('16px \"Kantumruy Pro\"','ក')"))
        g.screenshot(path=f"shots/pub-{w}.png")
