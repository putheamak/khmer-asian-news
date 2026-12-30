"""29 Dec (Mak): «ឱកាស / Opportunities» — public; new calls wait in a private box; three tabs, closing dates, edit/hide, the main-page box, the menus. Needs tools/local/start_server.sh. Run: python3 tools/local/check_opportunities.py docs"""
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
J = json.load(open(__import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/opps_fixture.json")); J["items"].append({**J["items"][0], "id": "opp-test-new", "title": "Test call", "title_km": "សាកល្បង"}); J["items"][-1].pop("public", None)      # a new call that waits
J["items"][-1].pop("closes", None); J["items"][-1]["always"] = True
FUND = [x for x in J["items"] if x["tab"] == "fund"]; STUDY = [x for x in J["items"] if x["tab"] == "study"]
NOW = "2026-12-30T09:00:00+07:00"      # the test always runs on this day
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, path="/opportunities/", now=NOW):
        ctx = b.new_context(viewport={"width": w, "height": h}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); pg.clock.set_fixed_time(now) if now else None; errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "/opportunities.json" in u: return r.fulfill(json=J)
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000" + path, wait_until="load"); pg.wait_for_timeout(1800); return pg, errs
    PUB = lambda L: [x for x in L if x.get("public")]; NEW = [x for x in J["items"] if not x.get("public")]
    mark = lambda i, st: call("/api/pubs/" + i, {"state": st, "title_km": None}, ed)
    for x in J["items"]: mark(x["id"], "draft")
    for who, tok in (("signed out", None), ("reader", reader), ("old sign-in", "bad.token")):
        a, e = page(tok); chk(f"{who}: the public calls, no private box, no editor buttons", a.locator("article").count() == len(PUB(FUND)) and a.locator(".pend,.ed").count() == 0 and "រង់ចាំពិនិត្យ" not in a.inner_text("main") and not e, str(e))
    a, e = page(None, path="/"); a.wait_for_timeout(1500); chk("signed out, main page: box with 4, no waiting line", a.locator(".oppr").count() == 4 and a.locator(".oppw").count() == 0 and not e, str(e)); a.screenshot(path="/tmp/opp-reader-home.png")
    a.click("[data-a=bmore]"); chk("signed out: link in the phone menu", a.locator("#bmore a[href='/opportunities/']").is_visible())
    for tok in (None, ed):
        g, e = page(tok, 1440, 900, "/"); o = g.evaluate("[...document.querySelectorAll('#navItems .ni')].map(x=>x.dataset.view||x.getAttribute('href'))"); chk("computer menu: right under Bayon", o[o.index("bayon") + 1] == "/opportunities/", str(o))
        x = g.evaluate("['[data-view=bayon]','[href=\"/opportunities/\"]'].map(q=>{const n=document.querySelector('#navItems '+q);return [Math.round(n.querySelector('svg').getBoundingClientRect().x),Math.round(n.querySelector('span').getBoundingClientRect().x)]})"); chk("same place for icon and word", x[0] == x[1], str(x)); g.screenshot(path=f"/tmp/menu-{'ed' if tok else 'out'}.png")
    for w, h in ((360, 800), (820, 1180), (1440, 900)):
        r, e = page(None, w, h); one = r.evaluate("document.documentElement.scrollWidth<=innerWidth"); r.screenshot(path=f"/tmp/opp-{w}-reader.png")
        r.click("a[href='#scholarships']"); r.wait_for_timeout(200); chk(f"{w}: reader, scholarships", r.locator("article").count() == len(PUB(STUDY)))
        r.click("a[href='#jobs']"); r.wait_for_timeout(200); chk(f"{w}: reader, jobs; no sideways scroll; no error", r.locator("article").count() == 1 + len(J["jobs"]["links"]) and one and r.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e, str(e))
        g, e = page(ed, w, h); chk(f"{w}: editor, private box with the new calls first", g.locator(".pend article").count() == len(NEW) and g.locator("main>article").count() == len(PUB(FUND)) and g.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e, str(e)); g.screenshot(path=f"/tmp/opp-{w}-editor.png")
        g, e = page(ed, w, h, "/"); g.wait_for_timeout(1500); chk(f"{w}: editor main page: 4 + the waiting line", g.locator(".oppr").count() == 4 + 1 and g.locator(".oppw").count() == 1 and g.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e, str(e)); g.screenshot(path=f"/tmp/opp-{w}-home.png")
    n = NEW[0]["id"]; g, e = page(ed, path="/opportunities/"); c = g.locator("#" + n)
    c.locator("[data-a=edit]").click(); c.locator("[name=tk]").fill("ចំណងជើងថ្មី"); c.locator("[type=submit]").click(); g.wait_for_timeout(600)
    r, _ = page(None); chk("editing a new call does not publish it", g.locator(".pend #" + n).count() == 1 and r.locator("#" + n).count() == 0)
    c.locator("[data-a=ok]").click(); g.wait_for_timeout(600); r, _ = page(None); chk("«publish»: readers see it, with his title", g.locator(".pend #" + n).count() == 0 and "ចំណងជើងថ្មី" in r.locator("#" + n).inner_text())
    g.locator("#" + n + " [data-a=hide]").click(); g.wait_for_timeout(600); r, _ = page(None); chk("hidden: gone for readers", r.locator("#" + n).count() == 0 and g.locator("#" + n + ".hid").count() == 1); mark(n, "draft")
    mark("opp-us-susi-2027", "hide"); r, _ = page(None, path="/"); r.wait_for_timeout(1500); chk("a hidden public call leaves the box", r.locator(".oppr").count() == 4 and r.locator(".oppr[href*=susi]").count() == 0); mark("opp-us-susi-2027", "draft")
    g, e = page(None, path="/opportunities/#opp-us-ugrad-2027"); chk("a link to one card opens its tab", g.locator("article.tg").get_attribute("id") == "opp-us-ugrad-2027"); g.click("[data-l=en]"); chk("English", "days left" in g.inner_text("main") and "never asks for money" in g.inner_text("main"))
    g, e = page(None, path="/opportunities/#scholarships", now="2027-01-11T14:59:00+07:00"); chk("11 Jan 14:59: JDS still there", "បិទថ្ងៃនេះ" in g.locator("#opp-jds-2027").inner_text())
    g, e = page(None, path="/opportunities/#scholarships", now="2027-01-11T15:01:00+07:00"); chk("11 Jan 15:01: JDS gone by itself", g.locator("#opp-jds-2027").count() == 0)
    # 29 Dec 22:01 (Mak): after signing out, an old repost must not look like «reposted»
    g, e = page(reader, path="/", now=None); i = g.locator("[data-a=rpost]").first.get_attribute("data-id"); q = f"[data-a=rpost][data-id='{i}']"; g.locator(q).first.click(); g.wait_for_timeout(600)
    if g.locator(q).first.get_attribute("aria-pressed") == "false": g.locator(q).first.click(); g.wait_for_timeout(600)      # reposted in an earlier test
    was = g.locator(q).first.get_attribute("aria-pressed"); g.evaluate("(()=>{const b=document.createElement('button');b.dataset.a='logout';(document.querySelector('[data-pg]')||document.getElementById('col')).append(b);b.click()})()"); g.wait_for_timeout(1200); chk("really signed out", g.evaluate("localStorage.getItem('kan_session')===null")); now2 = g.locator(q).first.get_attribute("aria-pressed"); chk("signed out: repost no longer green", was == "true" and now2 == "false", f"{was} -> {now2}")
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
