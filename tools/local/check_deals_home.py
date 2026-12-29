"""21 Dec (Mak): deals on the app's front page, PRIVATE — only editors see the «ការផ្តល់ជូនជិតអ្នក» strip on Home (For you)
and the «ការផ្តល់ជូន» menu link; signed-out readers and members see neither. Run check_deals.py first (it makes an
approved deal). Needs the local post server. Run: python3 tools/local/check_deals_home.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    tok = call("/api/auth/telegram", d)["token"]; call("/api/me/adult", {"adult": True}, tok); return tok
ed = sign(1001, "Mak"); mem = sign(890000 + int(time.time()) % 9999, "Reader")
live = call("/api/deals")["deals"]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
chk("there is at least one live deal to show (run check_deals.py first)", bool(live), len(live))
with sync_playwright() as p:
    b = p.chromium.launch()
    def look(token, w=412):
        ctx = b.new_context(viewport={"width": w, "height": 915}, service_workers="block"); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(token)})")
        pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(3500)
        return pg, errs
    pe, e1 = look(ed)
    chk("editor (phone): the deals strip shows on Home", pe.locator("section.dls:not(.oppb)").count() == 1)
    n = pe.locator("section.dls:not(.oppb) a.dlc").count()
    chk("editor: deal cards in the strip, each linking to /deals/#d…", n >= 1 and (pe.locator("a.dlc").first.get_attribute("href") or "").startswith("/deals/#d"), n)
    chk("editor: marked private", pe.locator(".dlpriv").count() == 1)
    pd, e4 = look(ed, 1366)
    chk("editor (computer): strip shows and the «ការផ្តល់ជូន» menu link", pd.locator("section.dls:not(.oppb)").count() == 1 and pd.locator("#navItems a[href='/deals/']").count() == 1)
    pm, e2 = look(mem)
    chk("member: no strip, no menu link", pm.locator("section.dls:not(.oppb)").count() == 0 and pm.locator("a[href='/deals/']").count() == 0)
    po, e3 = look(None)
    chk("signed out: no strip, no menu link", po.locator("section.dls:not(.oppb)").count() == 0 and po.locator("a[href='/deals/']").count() == 0)
    chk("no sideways scroll (editor, 412 px)", pe.evaluate("document.documentElement.scrollWidth<=412"))
    chk("no page errors", not (e1 + e2 + e3 + e4), (e1 + e2 + e3 + e4)[:3])
    pe.locator("section.dls:not(.oppb)").screenshot(path="/tmp/deals_strip.png")
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
