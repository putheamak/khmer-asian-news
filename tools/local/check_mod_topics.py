"""17 Dec: Moderation → Member topics (editors only). Needs the local post server (see check_reader_paging.py).
Run: python3 tools/local/check_mod_topics.py docs   — renames a member topic, hides it, shows it again, at phone size."""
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
ed = sign(1001, "Mak"); mem = sign(730000 + int(time.time()) % 9999, "Sokha")
name = f"Check topic {int(time.time()) % 100000}"
tid = call("/api/topics", {"name": name}, mem)["topic"]["id"]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 412, "height": 915}, service_workers="block"); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    def route(r):
        u = r.request.url
        if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
        if u.startswith("http://localhost:8000"): return r.continue_()
        return r.abort()
    pg.route("**/*", route)
    pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(ed)})")
    pg.goto("http://localhost:8000/index.html"); pg.wait_for_timeout(3000)
    pg.evaluate("()=>{const b=document.querySelector('[data-view=mod]');if(b)b.click()}"); pg.wait_for_timeout(1200)
    pg.evaluate("()=>document.querySelector('[data-mtab=topics]').click()"); pg.wait_for_timeout(1500)
    row = pg.locator(f"#mtN{tid}")
    if not row.count(): fails.append("topic row missing")
    else:
        row.fill(name + " renamed"); pg.click(f'[data-a=mtop][data-act=rename][data-id="{tid}"]'); pg.wait_for_timeout(1200)
        pg.click(f'[data-a=mtop][data-act=hide][data-id="{tid}"]'); pg.wait_for_timeout(1200)
        st = next(x for x in call("/api/mod/topics", token=ed)["topics"] if x["id"] == tid)
        print("after rename + hide:", st["name"], "hidden" if st["hidden"] else "shown")
        if st["name"] != name + " renamed" or not st["hidden"]: fails.append("rename/hide")
        if any(x["id"] == tid for x in call("/api/topics")["topics"]): fails.append("hidden topic still public")
        pg.screenshot(path="/tmp/mod_topics.png")
        pg.click(f'[data-a=mtop][data-act=show][data-id="{tid}"]'); pg.wait_for_timeout(1200)
        if not any(x["id"] == tid for x in call("/api/topics")["topics"]): fails.append("show again")
    print("errors", errs); fails += errs; b.close()
srv.shutdown(); print("FAIL: " + ", ".join(fails) if fails else "OK"); sys.exit(1 if fails else 0)
