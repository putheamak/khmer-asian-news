"""20 Dec (audit #6): «Open: taprom.com/#mod» in the editor's Telegram alert opens Moderation (was Home); a #… link opened
in a tab where the site is already open opens the item (was: only the address changed); Back then returns to Home.
Needs the local post server (see check_reader_paging.py). Run: python3 tools/local/check_hash_links.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    r = urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET"))
    return json.load(r)
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    tok = call("/api/auth/telegram", d)["token"]; call("/api/me/adult", {"adult": True}, tok); return tok
ed = sign(1001, "Mak"); mem = sign(760000 + int(time.time()) % 9999, "Sokha")
posts = call("/api/feed")["posts"]; old = posts[-1]["id"]        # a post further down the feed
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else ""))
    if not ok: fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token):
        ctx = b.new_context(viewport={"width": 412, "height": 915}, service_workers="block", is_mobile=True, has_touch=True); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(token)})")
        return pg, errs
    is_mod = "()=>!!document.querySelector('[data-mtab]')"
    # 1. the editor opens the alert link
    pg, errs = page(ed); pg.goto("http://localhost:8000/index.html#mod", wait_until="load"); pg.wait_for_timeout(4000)
    chk("editor: …/#mod opens Moderation", pg.evaluate(is_mod))
    chk("#mod leaves the address", "#mod" not in pg.url, pg.url)
    # 2. a member with the same link stays on Home
    pm, errs2 = page(mem); pm.goto("http://localhost:8000/index.html#mod", wait_until="load"); pm.wait_for_timeout(3500)
    chk("member: …/#mod does not open Moderation", not pm.evaluate(is_mod))
    # 3. site already open (Home), then a #… link in the same tab
    pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(3500)
    pg.evaluate(f"()=>{{const a=document.createElement('a');a.href='#u{old}';a.id='hl';document.body.appendChild(a);a.click()}}"); pg.wait_for_timeout(2500)
    opened = pg.evaluate(f"()=>!!document.querySelector('#col [data-u=\"{old}\"]')&&document.querySelectorAll('#col article').length<=3")
    chk("open tab: a #u… link opens that post", opened, pg.evaluate("()=>document.querySelectorAll('#col article').length"))
    chk("…and no 'Press Back again to leave' message", not pg.evaluate("()=>/Back again|ចុច ត្រឡប់ក្រោយ/.test(document.body.innerText)"))
    pg.go_back(); pg.wait_for_timeout(1500)
    chk("Back returns to Home's feed", pg.evaluate("()=>document.querySelectorAll('#col article').length") > 3)
    pg.evaluate("()=>{location.hash='mod'}"); pg.wait_for_timeout(2500)
    chk("open tab: #mod opens Moderation for the editor", pg.evaluate(is_mod))
    chk("no page errors", not errs and not errs2, (errs + errs2)[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
