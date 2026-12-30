"""30 Dec (Mak): addresses in posts and comments can be tapped; a website or document link shows a card; a link alone can be posted. Needs tools/local/start_server.sh. Run: python3 tools/local/check_links.py docs"""
import sys, threading, http.server, functools, json, urllib.error, hashlib, hmac, time, urllib.request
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
PNG = __import__("base64").b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
class S(http.server.BaseHTTPRequestHandler):      # a small website: a story, a PDF, a page that refuses
    def log_message(self, *a): pass
    def do_GET(self):
        def out(b, ct, code=200): self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        p = self.path
        if p.startswith("/story"): return out('<title>x</title><meta property="og:title" content="Panha wins in Tokyo"><meta property="og:description" content="The Cambodian fighter won in the second round."><meta property="og:image" content="/pic.png">'.encode(), "text/html; charset=utf-8")
        if p.startswith("/pic"): return out(PNG, "image/png")
        if p.endswith(".pdf"): return out(b"%PDF" + b"0" * 300000, "application/pdf")
        out(b"no", "text/html", 403)
threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", 8123), S).serve_forever, daemon=True).start(); SITE = "http://localhost:8123"
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
J = json.load(open(DOCS + "/opportunities.json")); J["items"].append({**J["items"][0], "id": "opp-test-new", "title": "Test call", "title_km": "សាកល្បង"}); J["items"][-1].pop("public", None)      # a new call that waits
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
            if "/api/link?url=https%3A%2F%2Fnews.example.com" in u: return r.fulfill(json={"card": {"t": "Panha wins in Tokyo", "d": "", "i": None, "k": None}})
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "/opportunities.json" in u: return r.fulfill(json=J)
            return r.continue_() if u.startswith(("http://localhost:8000", SITE)) else r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000" + path, wait_until="load"); pg.wait_for_timeout(1800); return pg, errs
    TXT = "Credit: www.taprom.com and https://doi.org/10.64202/wp.153.202512; and (2) DOI: 10.23880/jenr-16000300. សូមមើលtaprom.comសូមអរគុណ #ok"
    n = str(int(time.time()))[-6:]; post = lambda **k: call("/api/posts", {"kind": "post", "adult": True, **k}, ed)["post"]
    try: call("/api/me/adult", {"adult": True}, ed)
    except Exception: pass
    a = post(text=TXT); c = post(text="", link=f"{SITE}/story?{n}"); d = post(text="Report", link=f"{SITE}/Annual_report_2026.pdf?{n}"); x = post(text="Blocked", link=f"{SITE}/blocked/{n}")
    chk("server: a link alone is accepted, its card is ready at once", c["lc"]["t"] == "Panha wins in Tokyo" and c["status"] == "public"); chk("server: PDF with its name", d["lc"]["k"] == "PDF" and d["lc"]["t"] == "Annual report 2026", str(d["lc"])); chk("server: a site that refuses gives no card", x["lc"] is None)
    try: call("/api/link?url=" + SITE + "/story", None, None); chk("server: strangers cannot use the card service", False)
    except urllib.error.HTTPError as e: chk("server: strangers cannot use the card service", e.code == 401)
    for w, hh in ((360, 800), (820, 1180), (1440, 900)):
        g, e = page(None, w, hh, "/", None); P = lambda q: g.locator(f"article[data-u='{q['id']}']").first
        L = P(a).locator(".txt a").evaluate_all("l=>l.map(x=>[x.getAttribute('href'),x.target,x.textContent])")
        chk(f"{w}: every address in the text is a link", [l[0] for l in L] == ["https://taprom.com/", "https://doi.org/10.64202/wp.153.202512", "https://doi.org/10.23880/jenr-16000300", "https://taprom.com/"], str(L)); chk(f"{w}: other sites open in a new tab, ours stays here", [l[1] for l in L] == ["", "_blank", "_blank", ""]); chk(f"{w}: the hashtag still works", P(a).locator("[data-htag=ok]").count() == 1)
        k = P(c).locator("a.lcard"); chk(f"{w}: website card: title, words, site, link", "Panha wins in Tokyo" in k.inner_text() and "second round" in k.inner_text() and k.get_attribute("href") == c["link"]); P(c).scroll_into_view_if_needed(); g.wait_for_timeout(500); chk(f"{w}: its picture shows", k.locator("img").evaluate("i=>i.naturalWidth>0"))
        av = P(c).locator(".avb").first.bounding_box(); chk(f"{w}: the card does not cover the profile picture", k.bounding_box()["y"] >= av["y"] + av["height"] or k.bounding_box()["x"] >= av["x"] + av["width"])
        chk(f"{w}: document card: PDF and name", all(z in P(d).locator("a.lcard").inner_text() for z in ("PDF", "Annual report 2026"))); chk(f"{w}: no answer = the address, still a link", "/blocked/" in P(x).locator("a.lcard").inner_text())
        chk(f"{w}: no sideways scroll, no errors", g.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e, str(e)); g.screenshot(path=f"/tmp/link-{w}.png")
        with g.context.expect_page() as np: k.click()
        chk(f"{w}: a tap opens the website", np.value.url.startswith(SITE)); np.value.close()
    g, e = page(ed, 1440, 900, "/", None); g.locator("[data-a=newpost]").first.click(); g.wait_for_timeout(300); g.fill("#cTxt", f"Read this https://news.example.com/b{n} now"); g.wait_for_timeout(2000)
    chk("composer: address in the text shows its card before posting", "Panha wins in Tokyo" in g.inner_text("#cPrev") and g.evaluate("document.activeElement.id") == "cTxt"); g.screenshot(path="/tmp/link-comp.png")
    g.locator("[data-a=nolink]").click(); g.wait_for_timeout(200); chk("composer: ✕ removes the card", g.inner_text("#cPrev").strip() == ""); g.fill("#cTxt", f"https://news.example.com/c{n}"); g.wait_for_timeout(1500); g.locator("[data-a=csend]").click(); g.wait_for_timeout(2500)
    q = g.locator("article.up").first; chk("composer: only a link, posted with a card", q.locator("a.lcard").get_attribute("href") == f"https://news.example.com/c{n}" and not e, str(e))
    g.locator("[data-a=newpost]").first.click(); g.fill("#cTxt", "Metuk https://www.facebook.com/someone/posts/pfbid0abc"); g.wait_for_timeout(1500); chk("composer: a Facebook address in the text is seen as Facebook", "Facebook" in g.inner_text("#cPrev"))
    # an older post whose card is missing gets it when somebody opens the feed
    import subprocess; subprocess.run(["npx", "wrangler", "d1", "execute", "khmerasian", "--local", "--command", f"DELETE FROM link_cards WHERE url = '{c['link']}'"], cwd=DOCS + "/../server", capture_output=True)
    got = lambda: next(x for x in call("/api/feed")["posts"] if x["id"] == c["id"])["lc"]; gone = got(); time.sleep(62); got(); time.sleep(3); chk("a missing card comes back by itself", gone is None and bool(got()), str(gone)[:40])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
