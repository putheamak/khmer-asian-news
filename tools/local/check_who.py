"""29 Dec 22:30 (Mak): names of people who liked or reposted, under the buttons; the list; the notice. Needs tools/local/start_server.sh. Run: python3 tools/local/check_who.py docs"""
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
ed = sign(1001, "Mak"); reader = sign(990001, "Reader")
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
    r2 = sign(990002, "ដារ៉ា")
    for w, h in ((360, 800), (1440, 900)):
        g, e = page(reader, w, h, "/", None); L = g.locator("[data-a=like]"); i = [x for x in L.evaluate_all("a=>a.map(x=>x.dataset.id)") if not x.startswith('by-')][0]; q = f".actw[data-aw='{i}']"; A = lambda: g.locator(q).first
        for t in (reader, r2): call("/api/likes/" + i, {"on": False}, t); call("/api/reposts/" + i, {"on": False}, t)
        g.evaluate("localStorage.removeItem('kan_lknote')"); Y = lambda: A().locator("[data-a=like]").evaluate("b=>b.getBoundingClientRect().y+scrollY"); y = Y()      # place in the page: a scroll does not count
        if A().locator("[data-a=like]").get_attribute("aria-pressed") == "true": A().locator("[data-a=like]").click(); g.wait_for_timeout(500)
        A().locator("[data-a=like]").click(); g.wait_for_timeout(700)
        chk(f"{w}: my like shows «អ្នក» at once, the button stays in place", "អ្នក" in A().locator(".whol").inner_text() and abs(Y() - y) < 1, A().locator(".whol").inner_text() + f" {y}->{Y()}")
        chk(f"{w}: told once that the name shows", "ឈ្មោះរបស់អ្នកនឹងបង្ហាញ" in g.inner_text("#toast"))
        call("/api/likes/" + i, {"on": True, "named": True}, r2); call("/api/likes/" + i, {"on": True}); call("/api/reposts/" + i, {"on": True}, r2)
        o, e2 = page(None, w, h, "/", None); o.wait_for_timeout(800); t = o.locator(q).first.locator(".whol").inner_text(); chk(f"{w}: a signed-out reader sees the names and the rest as a number", "ដារ៉ា" in t and "Reader" in t and "1 នាក់ទៀត" in t, t)
        o.locator(q).first.scroll_into_view_if_needed(); o.screenshot(path=f"/tmp/who-{w}-line.png")
        o.locator(q).first.locator("button.whol").click(); o.wait_for_timeout(700); D = o.locator("#whoD"); chk(f"{w}: the list opens with 2 names and 1 without", D.locator(".frow").count() == 2 and "1 នាក់ទៀត" in D.inner_text()); o.screenshot(path=f"/tmp/who-{w}-list.png")
        D.locator("[data-wt=reposts]").click(); chk(f"{w}: the Repost tab", D.locator(".frow").count() == 1 and "ដារ៉ា" in D.inner_text())
        D.locator(".frow .nm").click(); o.wait_for_timeout(900); chk(f"{w}: a name opens the person's page", not o.evaluate("document.getElementById('whoD').open") and "ដារ៉ា" in o.inner_text("#col"))
        o.go_back(); o.wait_for_timeout(700); o.locator(q).first.locator("button.whol").click(); o.wait_for_timeout(500); o.keyboard.press("Escape"); chk(f"{w}: Esc closes", not o.evaluate("document.getElementById('whoD').open"))
        chk(f"{w}: no sideways scroll, no errors", o.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e and not e2, str(e + e2))
        A().locator("[data-a=like]").click(); g.wait_for_timeout(500); chk(f"{w}: like taken back: my name goes", "អ្នក" not in A().locator(".whol").inner_text())
        o, _ = page(None, w, h, "/", None); o.locator(q).first.locator("[data-a=like]").click(); o.wait_for_timeout(500); chk(f"{w}: a guest can like, no name is added", "អ្នក ," not in o.locator(q).first.inner_text() and "ឈ្មោះរបស់អ្នក" not in o.inner_text("#toast"))
    for t in (reader, r2, None): call("/api/likes/" + i, {"on": False}, t)
    call("/api/reposts/" + i, {"on": False}, r2); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
