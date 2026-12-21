"""(N) brand in the tab (15 Dec): N = AI summaries of the latest radar run, until seen (Home 10 s / opened)."""
import sys, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
D = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8798), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
j = json.load(open(D + "/radar-new.json")); n = sum(1 for r in j["stories"] if r.get("published") == j["updated"] and r.get("ai") and r.get("brief_km"))
ok = True
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 412, "height": 915})
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.goto("http://127.0.0.1:8798/index.html"); pg.wait_for_timeout(2500)
    t1 = pg.title(); print("expected", n, "| title:", t1); ok &= t1 == f"({n}) តាព្រហ្ម ខ្មែរ-អាស៊ី"
    pg.wait_for_timeout(10500); t2 = pg.title(); print("after 10 s on Home:", t2); ok &= t2 == "តាព្រហ្ម ខ្មែរ-អាស៊ី"
    pg.reload(); pg.wait_for_timeout(2500); t3 = pg.title(); print("reopened (already seen):", t3); ok &= t3 == "តាព្រហ្ម ខ្មែរ-អាស៊ី"
    pg.evaluate("localStorage.removeItem('kan_seenrun')"); pg.reload(); pg.wait_for_timeout(2500)
    pg.evaluate("()=>document.querySelector('[data-view=talk]').click()"); pg.wait_for_timeout(11000)
    t4 = pg.title(); print("10 s on another page (not Home):", t4); ok &= t4 == f"({n}) តាព្រហ្ម ខ្មែរ-អាស៊ី"
    b.close()
srv.shutdown(); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
