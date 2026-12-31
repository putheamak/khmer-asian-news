"""31 Dec (Mak): the New Year 2027 scene on Home. Needs tools/local/start_server.sh. Run: python3 tools/local/check_newyear.py docs"""
import sys, threading, http.server, functools, json
from datetime import datetime
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w, h, now, js="ok", reduced=False, lang=None):
        ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference"); g = ctx.new_page(); g.clock.install(time=datetime.fromisoformat(now)); errs = []
        g.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "newyear.js" in u and js == "missing": return r.fulfill(status=200, content_type="text/html", body="<!DOCTYPE html><html></html>")
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        g.route("**/*", route); g.goto("http://localhost:8000/", wait_until="load"); g.wait_for_timeout(2500)
        if lang: g.evaluate(f"document.querySelector('[data-lang={lang}]').click()"); g.wait_for_timeout(500)
        return g, errs
    for w, h in ((320, 640), (412, 915), (820, 1180), (1440, 900)):
        g, e = page(w, h, "2026-12-31T16:59:20+00:00"); N = g.locator("#col #nybox")
        chk(f"{w}: the scene is there with the countdown", N.count() == 1 and "រាប់ថយក្រោយ" in N.inner_text() and "០០ : ០០ :" in N.inner_text(), N.inner_text()[:80].replace("\n", " | "))
        box = N.bounding_box(); chk(f"{w}: fits, buttons big enough", g.evaluate("document.documentElement.scrollWidth<=innerWidth") and min(x["height"] for x in [N.locator("button").nth(i).bounding_box() for i in range(5)]) >= 44 and abs(box["height"] - 284) < 3, str(box))
        over = g.evaluate("(()=>{const b=[...document.querySelectorAll('#nybox .nyb button')];return b.some(x=>x.scrollWidth>x.clientWidth+1)})()"); chk(f"{w}: no button text is cut", not over)
        for n in ("fire", "wish", "lotus", "wish"): N.locator(f"[data-n={n}]").click(); g.wait_for_timeout(350)
        g.screenshot(path=f"/tmp/ny-{w}-a.png")
        g.evaluate("window.__c=document.querySelector('#nybox canvas');document.querySelector('[data-lang=km]').click()"); chk(f"{w}: a redraw keeps the same scene", g.evaluate("document.querySelector('#col #nybox canvas')===window.__c") and N.count() == 1)
        g.evaluate("document.querySelector('.ni[data-view=talk]').click()"); g.wait_for_timeout(400); chk(f"{w}: only on Home", N.count() == 0)
        g.evaluate("document.querySelector('.ni[data-view=home]').click()"); g.wait_for_timeout(600); chk(f"{w}: back on Home it is there, filled", N.count() == 1 and N.locator("canvas").count() == 1)
        g.clock.fast_forward(40000); g.wait_for_timeout(2600); chk(f"{w}: at midnight the greeting comes by itself", "សួស្តីឆ្នាំសកល ២០២៧" in N.inner_text() and "27" in N.locator("svg text").text_content()); g.screenshot(path=f"/tmp/ny-{w}-b.png")
        g.evaluate("document.querySelector('[data-lang=en]').click()"); g.wait_for_timeout(600); chk(f"{w}: English", "Happy New Year 2027" in N.inner_text() and "Fireworks" in N.inner_text())
        N.locator(".nyx").click(); g.wait_for_timeout(200); g.evaluate("document.querySelector('[data-lang=km]').click()"); a = N.count(); g.reload(); g.wait_for_timeout(1800); chk(f"{w}: closed stays closed", a == 0 and N.count() == 0); chk(f"{w}: no errors", not e, str(e))
    g, e = page(412, 915, "2027-01-03T16:59:00+00:00"); chk("3 Jan, 23:59: still there", g.locator("#nybox").count() == 1)
    g, e = page(412, 915, "2027-01-03T17:01:00+00:00"); chk("4 Jan: gone, file not loaded", g.locator("#nybox").count() == 0 and g.locator("#nyjs").count() == 0)
    g, e = page(412, 915, "2026-12-31T08:30:00+00:00", js="missing"); chk("file missing: no empty box, the news is there", g.locator("#nybox").count() == 0 and g.locator("#col article").count() > 3)
    g, e = page(412, 915, "2026-12-31T08:30:00+00:00", reduced=True); g.locator("#nybox [data-n=fire]").click(); chk("less motion asked: still picture, no errors", not e, str(e)); chk("8:30 h left is right", "០៨ : ៣០" in g.locator("#nybox").inner_text() or "០៨ : ២៩" in g.locator("#nybox").inner_text(), g.locator("#nybox .nyd").inner_text())
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
