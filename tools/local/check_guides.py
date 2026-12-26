"""26 Dec 15:57: docs/guide/ — drafts are hidden from readers, readable for the editor; nothing sticks out on a phone. python3 tools/local/check_guides.py docs [folder for pictures]"""
import sys, threading, http.server, functools, json, pathlib, yaml
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else ""; G = yaml.safe_load(open("guides.yaml"))["guides"]; bad = []
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8011), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
def ok(l, c, x=""): print(("PASS " if c else "FAIL ") + l, x if not c else ""); c or bad.append(l)
with sync_playwright() as p:
    b = p.chromium.launch()
    for who, w in (("reader", 390), ("editor", 390), ("editor", 768), ("editor", 1280)):
        c = b.new_context(viewport={"width": w, "height": 900}); pg = c.new_page(); errs = []; pg.on("pageerror", lambda x: errs.append(str(x)))
        pg.route("**/api/me", lambda r: r.fulfill(json={"user": {"editor": who == "editor"}}, headers={"Access-Control-Allow-Origin": "*"}))
        pg.add_init_script("localStorage.setItem('kan_session','x')")
        for s in [""] + [g["slug"] for g in G]:
            pg.goto(f"http://127.0.0.1:8011/guide/{s + '/' if s else ''}", wait_until="load"); pg.wait_for_timeout(350)
            draft = not s and all(g["status"] != "ok" for g in G) or any(g["slug"] == s and g["status"] != "ok" for g in G); vis = pg.locator("#page").is_visible()
            if who == "reader": ok(f"reader {s or 'list'}: {'hidden' if draft else 'open'}", vis != draft); continue
            ok(f"{w} {s or 'list'}: shown, nothing sticks out", vis and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), pg.evaluate("document.documentElement.scrollWidth"))
            if s == "lost-id-card":
                pg.select_option("#fp", "12"); pg.select_option("#fd", "1208"); ok("inspectorate of Sen Sok", "012 790 333" in pg.inner_text("#hit"))
                pg.select_option("#fc", label="គោកឃ្លាង"); ok("post of Kouk Khleang", "012 666 038" in pg.inner_text("#hit"), pg.inner_text("#hit"))
            if OUT and w != 768: pg.screenshot(path=f"{OUT}/{s or 'list'}_{w}.png", full_page=True)
        ok(f"{who} {w}: no script errors", not errs, errs)
print("ALL PASS" if not bad else f"FAILED {bad}"); sys.exit(bool(bad))
