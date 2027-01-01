"""2 Jan 2027 (Mak): the Share kit (docs/kit/). Needs tools/local/start_server.sh. Run: python3 tools/local/check_kit.py docs [pictures folder]
Khmer letters in the pictures: (cd /tmp/ff && npm i @fontsource/kantumruy-pro @fontsource/moul)"""
import base64, functools, hashlib, hmac, http.server, json, os, sys, threading, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOT = sys.argv[2] if len(sys.argv) > 2 else ""; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"; FF = "/tmp/ff/node_modules/@fontsource/"
def call(path, body=None, token=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})))
def sign(tg):
    d = {"id": str(tg), "first_name": "T", "auth_date": str(int(time.time()))}
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), "\n".join(f"{k}={d[k]}" for k in sorted(d)).encode(), hashlib.sha256).hexdigest(); return call("/api/auth/telegram", d)["token"]
ed, reader = sign(1001), sign(896000 + int(time.time()) % 9999)
css = "".join(f"@font-face{{font-family:'{n}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(f, 'rb').read()).decode()});unicode-range:{u}}}" for n, d, w, s, u in
              [(a, b, w, s, u) for a, b, ws in (("Kantumruy Pro", "kantumruy-pro", (400, 500, 700)), ("Moul", "moul", (400,))) for w in ws for s, u in (("khmer", "U+1780-17FF,U+19E0-19FF,U+200C-200D,U+25CC"), ("latin", "U+0000-00FF,U+2000-206F,U+20AC"))] if os.path.exists(f := f"{FF}{d}/files/{d}-{s}-{w}-normal.woff2"))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
NOW = time.time(); J = json.load(open(DOCS + "/opportunities.json")); fails = []
live = [x for x in J["items"] if x.get("public") and not x.get("soon") and (not x.get("closes") or time.mktime(time.strptime(x["closes"][:19], "%Y-%m-%dT%H:%M:%S")) > NOW)]
def chk(l, ok, extra=""): print(("PASS " if ok else "FAIL ") + l, extra); ok or fails.append(l)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(tok, w, h, path="/kit/"):
        c = b.new_context(viewport={"width": w, "height": h}, permissions=["clipboard-read", "clipboard-write"]); g = c.new_page(); g.errs = []; g.on("pageerror", lambda e: g.errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "fonts.googleapis" in u: return r.fulfill(content_type="text/css", body=css)
            return r.continue_() if u.startswith(("http://localhost:8000", "data:", "blob:")) else r.abort()
        g.route("**/*", route); tok and g.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(tok)})"); g.goto("http://localhost:8000" + path); g.wait_for_timeout(1500); return g
    for who, tok in (("signed out", None), ("reader", reader)):
        g = page(tok, 412, 900); chk(who + ": only the lock message", g.locator("textarea,canvas,table").count() == 0 and "និពន្ធនាយក" in g.inner_text("main"))
    for w, h in ((360, 760), (1366, 900)):
        g = page(ed, w, h); n = g.locator(".card:nth-of-type(2) .row").count(); ok = lambda: g.evaluate("document.documentElement.scrollWidth<=innerWidth")
        chk(f"{w}: all public calls + the list, nothing that waits", n == len(live) + 1 and not any(x["title_km"] in g.inner_text("main") for x in J["items"] if not x.get("public")) and ok(), f"{n} {len(live)}")
        SHOT and g.screenshot(path=f"{SHOT}/kit-{w}-list.png", full_page=True)
        for x in live + [{"id": "opps"}]:
            g.evaluate("i=>location.hash=i", x["id"]); g.wait_for_timeout(500)
            for ch in ("fb", "gr", "tg", "tt", "pt"):
                g.click(f"[data-tab={ch}]"); g.wait_for_timeout(60); s = g.input_value("#w1")
                if x.get("closes") and ch == "fb" and f"ថ្ងៃទី{''.join('០១២៣៤៥៦៧៨៩'[int(c)] for c in str(int(x['closes'][8:10])))} " not in s: chk(f"{x['id']}: the day in Cambodia", False)
                bad = [k for k in ("undefined", "null", "NaN") if k in s]; link = f"taprom.com/s/{x['id']}?f={ch}"
                if bad or not ok() or (link in s) != (ch in ("tg", "pt")) or (ch in ("fb", "gr") and (link not in g.input_value("#w2") or "http" in s.replace(x.get("note_km") or "", ""))): chk(f"{w} {x['id']} {ch}", False, str(bad) + s[:80])
            if SHOT and w == 1366:
                for i, k in enumerate(g.evaluate("[...document.querySelectorAll('#cv canvas')].map(c=>c.toDataURL('image/jpeg',.8))")): open(f"{SHOT}/pic-{x['id']}-{i}.jpg", "wb").write(base64.b64decode(k.split(",")[1]))
                if x["id"] != "opps": open(f"{SHOT}/wide-{x['id']}.jpg", "wb").write(base64.b64decode(g.evaluate("i=>wide(get(i)).toDataURL('image/jpeg',.8)", x["id"]).split(",")[1]))
        g.click("[data-tab=gr]"); a = g.input_value("#w1"); g.click("[data-first]"); chk(f"{w}: another first line", a.split("\n")[0] != g.input_value("#w1").split("\n")[0])
        g.click("[data-copy=w1]"); g.wait_for_timeout(150); chk(f"{w}: copy", g.evaluate("navigator.clipboard.readText()").replace("\r", "") == g.input_value("#w1"))
        g.click("[data-mark]"); g.wait_for_timeout(700); chk(f"{w}: marked as posted", "✓" in g.inner_text("[data-tab=gr]")); g.click("[data-mark]"); g.wait_for_timeout(700); chk(f"{w}: taken back", "✓" not in g.inner_text("[data-tab=gr]"))
        with g.expect_download() as d: g.click("[data-dl=story]")
        chk(f"{w}: picture file", d.value.suggested_filename == "taprom-opps-story.jpg")
        SHOT and g.screenshot(path=f"{SHOT}/kit-{w}-one.png", full_page=True)
        g.evaluate("location.hash='page'"); g.wait_for_timeout(600); chk(f"{w}: Facebook Page help", g.locator("textarea").count() == 4 and len(g.input_value("#k_bio")) <= 101 and ok()); SHOT and g.screenshot(path=f"{SHOT}/kit-{w}-page.png", full_page=True)
        g.click("[data-l=en]"); g.wait_for_timeout(300); chk(f"{w}: English, no error", "Create the Facebook Page" in g.inner_text("main") and not g.errs, str(g.errs))
    g = page(ed, 412, 900, "/opportunities/"); chk("opportunities: button for the editor", g.locator("a[href^='/kit/#opp-']").count() > 3 and g.locator("a[href='/kit/']").count() == 1)
    g.locator("[data-a=share]").first.click(); g.wait_for_timeout(200); chk("a reader's link has its own preview", g.evaluate("navigator.clipboard.readText()").startswith("https://taprom.com/s/opp-"))
    g = page(reader, 412, 900, "/opportunities/"); chk("readers see no kit", g.locator("a[href^='/kit']").count() == 0); b.close()
srv.shutdown(); print("FAIL " + "; ".join(fails) if fails else "OK"); sys.exit(bool(fails))
