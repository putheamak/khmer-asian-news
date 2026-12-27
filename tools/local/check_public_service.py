"""27 Dec (Mak): Bayon → «សេវាសាធារណៈ / Public service» next to Courses: every reader sees it, groups in order, the player opens and Back closes it, a shared
link #by-<id> opens the video, Khmer/English, no sideways scrolling. Needs the local post server.  Run: python3 tools/local/check_public_service.py docs [pictures folder]"""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
D = json.loads((Path(DOCS) / "bayon-public.json").read_text(encoding="utf-8"))["groups"]; N = sum(len(g["videos"]) for g in D); fails = []
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)).serve_forever, daemon=True).start()
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
def route(r):
    u = r.request.url
    if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
    if u.startswith("http://localhost:8000"): return r.continue_()
    if "i.ytimg.com" in u: return r.fulfill(body='<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360"><rect width="480" height="360" fill="#8aa"/></svg>', content_type="image/svg+xml")
    return r.abort()
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, name in ((360, 740, "phone"), (412, 915, "phone-big"), (820, 1180, "tablet"), (1366, 768, "computer")):
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900, service_workers="block"); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.route("**/*", route)
        pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(2000)
        pg.evaluate("document.querySelector('[data-view=bayon]').click()"); pg.wait_for_timeout(1200)
        order = pg.evaluate("[...document.querySelectorAll('.byrow [data-a=bycr],.byrow [data-a=byps]')].map(x=>x.dataset.a)")
        chk(f"{name}: the tab is right after Courses", order == ["bycr", "byps"])
        pg.locator("[data-a=byps]").click(); pg.wait_for_timeout(600)
        chk(f"{name}: {N} videos in {len(D)} groups", pg.locator(".byg .byc").count() == N and pg.locator(".skh").count() == len(D))
        chk(f"{name}: no sideways scrolling", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        chk(f"{name}: the chosen chip is in sight", pg.evaluate("(()=>{const r=document.querySelector('[data-a=byps]').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})()"))
        if OUT: pg.screenshot(path=f"{OUT}/{name}.png")
        pg.locator("[data-a=byopen]").nth(1).click(); pg.wait_for_timeout(700)
        chk(f"{name}: the player opens at the tapped video", pg.locator("#byx").count() == 1 and pg.locator("#byx iframe").first.get_attribute("src").split("/embed/")[1][:11] == D[0]["videos"][1]["id"])
        pg.go_back(); pg.wait_for_timeout(500)
        chk(f"{name}: Back closes it, still in the tab", pg.locator("#byx").count() == 0 and pg.locator(".pubnote").count() == 1)
        pg.locator("[data-bymode=docs]").click(); pg.wait_for_timeout(400)
        chk(f"{name}: Documentaries leaves the tab", pg.locator(".pubnote").count() == 0)
        vid = D[1]["videos"][2]["id"]; p2 = ctx.new_page(); p2.route("**/*", route); p2.goto(f"http://localhost:8000/index.html?l=en#by-{vid}", wait_until="load"); p2.wait_for_timeout(3000)
        chk(f"{name}: a shared link opens the video", p2.locator("#byx iframe").count() == 1 and vid in p2.locator("#byx iframe").first.get_attribute("src"))
        chk(f"{name}: no script errors", not errs, str(errs)); ctx.close()
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(bool(fails))
