"""Like Cloudflare Pages: /index.html → 308 to /. First visit, then reopen twice with the service worker active:
the page must open every time (a saved redirect used to break it, 15 Dec)."""
import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright
D = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.split("?")[0] == "/index.html":
            self.send_response(308); self.send_header("Location", "/"); self.end_headers(); return
        return super().do_GET()
    do_HEAD = do_GET
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8795), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
ok = True
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True)
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
    for i, url in enumerate(["http://127.0.0.1:8795/", "http://127.0.0.1:8795/", "http://127.0.0.1:8795/", "http://127.0.0.1:8795/index.html"]):
        try:
            pg.goto(url, wait_until="load"); pg.wait_for_timeout(2500)
            n = pg.locator("article.post").count(); sw = pg.evaluate("!!navigator.serviceWorker.controller")
            print(("PASS" if n else "FAIL"), f"visit {i+1} {url[-11:]}: posts {n}, offline copy active {sw}")
            ok &= n > 0
        except Exception as e:
            print("FAIL", f"visit {i+1}:", str(e)[:120]); ok = False
    b.close()
srv.shutdown(); sys.exit(0 if ok else 1)
