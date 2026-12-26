"""26 Dec 16:27 (Mak): a post goes back to its OWN network as the original; to another network it goes with our link (the writer's card). python3 tools/local/check_share_nets.py docs [picture]"""
import functools, http.server, sys, threading, time, urllib.parse
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=sys.argv[1])); threading.Thread(target=srv.serve_forever, daemon=True).start()
O = f"http://127.0.0.1:{srv.server_port}"; bad = 0
L = {"facebook": "https://www.facebook.com/page/posts/123456789012345", "linkedin": "https://www.linkedin.com/feed/update/urn:li:activity:7540000000000000001", "telegram": "https://t.me/channel/55",
     "tiktok": "https://www.tiktok.com/@a/video/7400000000000000001", "x": "https://x.com/a/status/1800000000000000001", "youtube": "https://youtu.be/abcdefghijk", "": ""}
def ok(c, m):
    global bad; bad += not c; print("PASS" if c else "FAIL", m)
with sync_playwright() as p:
    b = p.chromium.launch()
    for W in (360, 820, 1300):
        c = b.new_context(viewport={"width": W, "height": 850}, service_workers="block"); pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        P = [{"id": 71 + i, "created": int(time.time()) - i * 9, "text": f"post {k or 'words'}", "link": l or None, "platform": k or None, "status": "public", "user": {"id": 1, "name": "Mak"}} for i, (k, l) in enumerate(L.items())]
        c.route("**/*", lambda r: r.fulfill(json={"posts": P, "more": False}, headers={"Access-Control-Allow-Origin": "*"}) if "/api/feed" in r.request.url else r.continue_() if r.request.url.startswith(O) and "/api/" not in r.request.url else r.abort())
        pg.goto(O + "/"); pg.wait_for_timeout(2500)
        pg.evaluate("window.scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(900)
        for q in P:
            k, own = q["platform"] or "", q["link"]
            H = pg.evaluate("i=>[...document.querySelectorAll(`.actw[data-aw=\"u${i}\"] .share a`)].map(a=>[a.textContent,a.href])", q["id"]); T = {n: urllib.parse.unquote(h) for n, h in H}
            for n in ("Telegram", "Facebook", "LinkedIn"):
                mine = k in (n.lower(), "youtube"); ok(n in T and (own in T[n] if mine else f"/s/u{q['id']}?" in T[n]), f"{W}: {k or 'words'} → {n}: {'the original' if mine else 'our link, writer card'}")
            ok(k in ("", "youtube") or H[0][0].lower().startswith(k), f"{W}: {k or 'words'}: own network comes first ({H[0][0] if H else '-'})")
        pg.evaluate("document.querySelector('.actw[data-aw=\"u72\"] [data-a=share]').click()"); pg.wait_for_timeout(400)
        ok(pg.evaluate("[...document.querySelectorAll('.share.open')].every(e=>e.scrollWidth<=e.clientWidth+1)&&document.documentElement.scrollWidth<=innerWidth"), f"{W}: the row fits"); ok(not errs, f"{W}: no script errors {errs}")
        if len(sys.argv) > 2 and W == 360: pg.locator(".share.open").scroll_into_view_if_needed(); pg.screenshot(path=sys.argv[2])
print("ALL PASS" if not bad else f"FAILED {bad}"); sys.exit(bool(bad))
