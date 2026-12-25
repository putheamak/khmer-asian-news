"""25 Dec: LinkedIn posts in one template — same word size for every post, box ends with the post, a tall picture whole; it opens large and
Back / Esc / a tap closes it without leaving the page. Stand-in LinkedIn (no internet). python3 tools/local/check_linkedin.py docs"""
import functools, http.server, json, sys, threading, time, urllib.parse
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=sys.argv[1] if len(sys.argv) > 1 else "docs")); threading.Thread(target=srv.serve_forever, daemon=True).start()
O = f"http://127.0.0.1:{srv.server_port}"; U = "https://www.linkedin.com/feed/update/urn:li:activity:754000000000000000"
TALL = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1280"><rect width="900" height="1280" fill="#246"/></svg>'
WORDS = ["A short line."]; I = {"1": {"kind": "image", "imgs": 1, "img": "https://media.licdn.com/tall"}, "2": {"kind": "video", "imgs": 0, "ratio": 1.83}, "3": {"kind": "text", "imgs": 0}}
WANT = {"1": 76 + 21 + 4 + 400 + 104, "3": 76 + 21 + 104}
VIDEO = lambda w: 76 + 21 + 4 + (w - 2) * 9 / 16 + 104
POSTS = [{"id": 70 + int(n), "created": int(time.time()) - int(n) * 9, "text": "t" + n, "link": U + n, "platform": "web", "status": "public", "user": {"id": 1, "name": "Mak"}} for n in I]; bad = 0
def ok(c, m):
    global bad; bad += not c; print("PASS" if c else "FAIL", m)
with sync_playwright() as p:
    b = p.chromium.launch()
    for W, H in ((390, 844), (820, 1180), (1500, 1000)):
        c = b.new_context(viewport={"width": W, "height": H}, service_workers="block"); pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        def route(r):
            u = r.request.url; A = {"Access-Control-Allow-Origin": "*"}
            if u.startswith(O) and "/api/" not in u: return r.continue_()
            if "/api/li" in u and "v=" not in u: return r.fulfill(json={"ok": True, "words": WORDS, "kind": "other", "imgs": 0}, headers=A)   # an old saved answer
            if "/api/li" in u: return r.fulfill(json={"ok": True, "words": WORDS, **I[urllib.parse.unquote(u)[-1]]}, headers=A)
            if "/api/feed" in u: return r.fulfill(json={"posts": POSTS, "more": False}, headers=A)
            if "licdn.com" in u: return r.fulfill(body=TALL, content_type="image/svg+xml")
            if "linkedin.com/embed" in u: return r.fulfill(body="<article>x</article>", content_type="text/html")
            return r.abort()
        c.route("**/*", route); pg.goto(O + "/"); pg.wait_for_timeout(2500); S = []
        for n in I:
            pg.evaluate("i=>document.getElementById('ec-'+i).scrollIntoView({block:'center'})", 70 + int(n)); pg.wait_for_timeout(1500)
            x = pg.evaluate("i=>{const f=document.querySelector('#ec-'+i+' iframe'),s=f.closest('.lis');return [f.offsetHeight,s.style.transform.match(/scale\\((.*)\\)/)[1],f.offsetWidth,document.querySelector('#ec-'+i+' .fbs').getBoundingClientRect().height]}", 70 + int(n)); S.append(x[1])
            if n in WANT: ok(abs(x[0] - WANT[n]) <= 1, f"{W}: post {n} height {x[0]} = {WANT[n]}")
            if n == "2": ok(abs(x[0] - VIDEO(x[2])) <= 1.5, f"{W}: video height {x[0]} = {VIDEO(x[2]):.0f}")
            ok(x[2] >= 370 and abs(x[3] - x[0] * float(x[1])) <= 4, f"{W}: buttons on one row, nothing left under the post")
        ok(len(set(S)) == 1, f"{W}: one word size for all posts ({S[0]})")
        pic = "#ec-71 .lipic"; ok(pg.locator(".lipic").count() == 1, f"{W}: only the tall picture is laid whole")
        for how in ("tap", "Escape", "Back"):
            pg.locator(pic).scroll_into_view_if_needed(); y = pg.evaluate("scrollY"); pg.evaluate("document.querySelector('#ec-71 .lipic').click()"); pg.wait_for_timeout(200)
            r = pg.evaluate("()=>{const i=document.querySelector('#picv img');if(!i)return null;const r=i.getBoundingClientRect();return [r.width,r.height]}"); ok(bool(r) and r[0] <= W + 1 and r[1] <= H + 1 and r[1] > 300, f"{W}: opens large {r}")
            if how == "tap": pg.mouse.click(W / 2, H / 2)
            elif how == "Escape": pg.keyboard.press("Escape")
            else: pg.evaluate("history.back()")
            pg.wait_for_timeout(400); ok(pg.locator("#picv").count() == 0 and abs(pg.evaluate("scrollY") - y) < 3 and pg.locator("#ec-71 iframe").count() == 1, f"{W}: {how} closes it, same place")
        ok(not errs, f"{W}: no script error {errs[:1]}"); ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"{W}: no sideways scroll"); c.close()
    b.close()
print("ALL PASS" if not bad else f"{bad} FAIL"); sys.exit(bool(bad))
