"""29 Dec (Mak): «ឱកាស / Opportunities» — editors only; three tabs, closing dates, edit/hide, the main-page box, the menus. Needs tools/local/start_server.sh. Run: python3 tools/local/check_opportunities.py docs"""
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
    return call("/api/auth/telegram", d)["token"]
ed = sign(1001, "Mak"); reader = sign(897000 + int(time.time()) % 9999, "Reader")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
J = json.load(open(DOCS + "/opportunities.json")); FUND = [x for x in J["items"] if x["tab"] == "fund"]; STUDY = [x for x in J["items"] if x["tab"] == "study"]
NOW = "2026-12-30T09:00:00+07:00"      # the test always runs on this day
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, path="/opportunities/", now=NOW):
        ctx = b.new_context(viewport={"width": w, "height": h}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); pg.clock.set_fixed_time(now) if now else None; errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000" + path, wait_until="load"); pg.wait_for_timeout(1800); return pg, errs
    a, e0 = page(None); chk("signed out: sign-in message, no list", "ចូលគណនី" in a.inner_text("main") and a.locator("article").count() == 0 and a.locator("#tabs").is_hidden())
    r, e1 = page(reader); chk("reader: private, no list", "ឯកជន" in r.inner_text("main") and r.locator("article").count() == 0)
    m, e2 = page(reader, path="/"); chk("reader main page: no box, no link", m.locator(".oppb").count() == 0 and m.locator("a[href^='/opportunities']").count() == 0)
    for x in J["items"]: call("/api/pubs/" + x["id"], {"state": "draft"}, ed)
    for w, h in ((360, 800), (820, 1180), (1440, 900)):
        g, e = page(ed, w, h); chk(f"{w}: funding first, all open calls", g.locator("article").count() == len(FUND), g.inner_text("#cnt"))
        ok = lambda: g.evaluate("document.documentElement.scrollWidth<=innerWidth"); one = ok(); g.screenshot(path=f"/tmp/opp-{w}-fund.png", full_page=True)
        g.click("a[href='#scholarships']"); g.wait_for_timeout(200); chk(f"{w}: scholarships", g.locator("article").count() == len(STUDY)); g.screenshot(path=f"/tmp/opp-{w}-study.png")
        g.click("a[href='#jobs']"); g.wait_for_timeout(200); chk(f"{w}: jobs = guide + links, no search", g.locator("article").count() == 1 + len(J["jobs"]["links"]) and g.locator("#q").is_hidden()); g.screenshot(path=f"/tmp/opp-{w}-jobs.png", full_page=True)
        chk(f"{w}: no sideways scroll, no error", one and ok() and not e, str(e))
        g, e = page(ed, w, h, "/"); g.wait_for_timeout(1500); chk(f"{w}: main page box has 3, soonest first", g.locator(".oppr").count() == 3 and "opp-us-susi" in g.locator(".oppr").first.get_attribute("href"), str(e)); chk(f"{w}: main page not wider", g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.screenshot(path=f"/tmp/opp-{w}-home.png")
        if w == 360: g.click("[data-a=bmore]"); chk("phone: link in the «more» menu", g.locator("#bmore a[href='/opportunities/']").is_visible())
        elif w == 1440: chk("computer: link in the menu", g.locator("#navItems a[href='/opportunities/']").is_visible())
    g, e = page(ed, path="/opportunities/#opp-us-ugrad-2027"); chk("a link to one card opens its tab", g.locator("article.tg").get_attribute("id") == "opp-us-ugrad-2027" and g.locator("#tabs a[aria-current]").get_attribute("href") == "#scholarships")
    c = g.locator("#opp-us-ugrad-2027"); c.locator("[data-a=edit]").click(); c.locator("[name=tk]").fill("ចំណងជើងថ្មី"); c.locator("[type=submit]").click(); g.wait_for_timeout(600)
    chk("edit: new title, checked", "ចំណងជើងថ្មី" in c.inner_text() and "ពិនិត្យដោយនិពន្ធនាយក" in c.inner_text())
    g.locator("#opp-us-susi-2027 [data-a=hide]").click(); g.wait_for_timeout(600); g.click("[data-l=en]"); chk("English", "days left" in g.inner_text("main"))
    g2, e = page(ed, path="/"); g2.wait_for_timeout(1500); chk("a hidden call leaves the main-page box", g2.locator(".oppr").count() == 3 and g2.locator(".oppr[href*=susi]").count() == 0)
    call("/api/pubs/opp-us-susi-2027", {"state": "draft"}, ed)
    g, e = page(ed, path="/opportunities/#scholarships", now="2027-01-11T14:59:00+07:00"); chk("11 Jan 14:59: JDS still there, closes today", "បិទថ្ងៃនេះ" in g.locator("#opp-jds-2027").inner_text() and g.locator("#opp-us-susi-2027").count() == 0)
    g, e = page(ed, path="/opportunities/#scholarships", now="2027-01-11T15:01:00+07:00"); chk("11 Jan 15:01: JDS gone by itself", g.locator("#opp-jds-2027").count() == 0)
    g, e = page(ed, path="/opportunities/", now="2027-03-02T09:00:00+07:00"); chk("March: only the calls without a date stay", g.locator("article").count() == sum(not x.get("closes") for x in FUND))
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
