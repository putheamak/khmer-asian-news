"""20 Dec: a Facebook post in a Page's feed (or the Following tab) must open, not stay a grey «កំពុងបើក Facebook…» box.
Cause found: the embed loader looked the post up only in Home's loaded posts (+ profile, moderation), so a Page post older
than Home's newest 50 was never found. Needs the local post server (see check_reader_paging.py).
Run: python3 tools/local/check_page_embeds.py docs"""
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
ed = sign(1001, "Mak"); s = int(time.time()) % 100000
pid = call("/api/me/pages", {"name_km": "ទំព័រសាកល្បង", "name_en": "Test Page", "handle": f"testpg{s}", "kind": "business",
                             "site": "https://example.com", "about": "test"}, ed)["page"]["id"]
call(f"/api/mod/pages/{pid}", {"action": "approve"}, ed)
FB = "https://www.facebook.com/SomeOutlet/posts/pfbid0abc" + str(s)
post = call("/api/posts", {"text": "Page post with Facebook", "link": FB, "topic": "society", "as_page": pid}, ed)["post"]
for i in range(60): call("/api/posts", {"text": f"newer post {s} {i}", "topic": "society"}, ed)   # push it out of Home's newest 50
slug = f"p{pid}"
FAKE_FB = "window.FB={XFBML:{parse:(el,cb)=>{(el||document).querySelectorAll('.fb-post,.fb-video').forEach(d=>{if(d.querySelector('iframe'))return;const f=document.createElement('iframe');f.title='fbpost';f.style.cssText='width:350px;height:400px;border:0';d.appendChild(f)});cb&&cb()}}};"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def check(n, ok, info=""):
    print(("PASS " if ok else "FAIL ") + n, info); ok or fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 412, "height": 915}, service_workers="block", is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    def route(r):
        u = r.request.url
        if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
        if u.startswith("http://localhost:8000"): return r.continue_()
        if "facebook.com/plugins" in u: return r.fulfill(status=200, content_type="text/html", body="<body style='background:#123'>fb</body>")
        if "connect.facebook.net" in u: return r.fulfill(status=200, content_type="application/javascript", body="")
        return r.abort()
    pg.route("**/*", route); pg.add_init_script(FAKE_FB)
    pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(ed)})")
    pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(3000)
    inhome = post["id"] in [x["id"] for x in call("/api/feed")["posts"]]
    check("the Page's Facebook post is NOT among Home's loaded posts (the case of 18 Dec)", not inhome)
    pg.evaluate(f"()=>{{const b=document.createElement('button');b.dataset.page='{slug}';b.id='go';document.getElementById('col').prepend(b);b.click()}}"); pg.wait_for_timeout(2500)
    box = f"#ec-{post['id']}"
    check("Page view shows the post", pg.locator(box).count() == 1)
    pg.locator(box).scroll_into_view_if_needed(); pg.wait_for_timeout(3000)
    st = pg.evaluate(f"""()=>{{const b=document.querySelector('{box}');return {{loading:/កំពុងបើក Facebook|Opening Facebook/.test(b.textContent),
        frames:b.querySelectorAll('iframe,.fbc,.fb-post,.fb-video').length}}}}""")
    check("Page view: the Facebook post opens (no grey «កំពុងបើក Facebook…» box)", not st["loading"] and st["frames"] > 0, st)
    check("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
