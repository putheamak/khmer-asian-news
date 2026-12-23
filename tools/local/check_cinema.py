"""23 Dec: the private cinema page. No server needed (sign-in is played by the test). Run: python3 tools/local/check_cinema.py docs [picture folder]
Uses docs/cinema.json as it is; the clock is set to the programme's own evening."""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
D = json.load(open(f"{DOCS}/cinema.json")); day = D["tonight"]["date"]; fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#33406f"/><stop offset="1" stop-color="#7a2a45"/></linearGradient></defs><rect width="320" height="180" fill="url(#g)"/></svg>'
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    def page(role, at, w=390, path="/cinema/"):
        ctx = b.new_context(viewport={"width": w, "height": 844}, has_touch=w < 900, timezone_id="Asia/Phnom_Penh"); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if "/api/me" in u: return r.fulfill(json={"user": None if role is None else {"id": 1, "name": "M", "editor": role == "ed"}}, headers={"Access-Control-Allow-Origin": "*"})
            if "ytimg.com" in u: return r.fulfill(body=SVG, content_type="image/svg+xml")
            if "youtube" in u: return r.fulfill(body="<p style='color:#fff'>player</p>", content_type="text/html")
            if u.startswith("http://127.0.0.1:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route); pg.clock.set_fixed_time(f"{at}:00+07:00")
        pg.add_init_script("try{localStorage.setItem('kan_session','x')}catch(e){}" if role else "")
        pg.goto("http://127.0.0.1:8000" + path); pg.wait_for_timeout(700); return pg, errs
    for role, word in ((None, "ចូលគណនី"), ("reader", "ឯកជន")):
        g, _ = page(role, day + "T19:30"); chk(f"{role or 'signed out'}: no programme", word in g.inner_text("main") and g.locator(".show").count() == 0)
    g, e = page("ed", day + "T16:00")
    chk("before 7 pm: tonight is closed, with reminders", g.locator(".show[data-st=wait]").count() == g.locator(".show").count() > 5 and g.locator(".rem").count() == g.locator(".show").count())
    href = g.locator(".rem").first.get_attribute("href"); chk("reminder is at 7 pm Cambodia (12:00 UTC)", day.replace("-", "") + "T120000Z" in href.replace("%2F", "/"), href[:120])
    if SHOTS: g.screenshot(path=f"{SHOTS}/phone_16h.png", full_page=True)
    g.select_option("#fk", "20:50"); g.wait_for_timeout(200); chk("test clock: 8:50 pm opens shows", g.locator(".show[data-st=open],.show[data-st=now]").count() > 2)
    g, e = page("ed", day + "T20:50")
    st = [x.get_attribute("data-st") for x in g.locator(".show").all()]; chk("8:50 pm: playing, open and waiting shows", {"now", "open", "wait"} <= set(st), str(st))
    chk("nothing plays by itself", g.locator("iframe").count() == 0)
    g.locator(".pic:not([disabled])").first.click(); g.wait_for_timeout(300); chk("tap plays", g.locator("dialog[open] iframe").count() == 1)
    g.go_back(); g.wait_for_timeout(400); chk("phone Back closes the player, same page", g.locator("iframe").count() == 0 and g.url.endswith("/cinema/") and g.locator(".show").count() > 0)
    g.locator(".pic:not([disabled])").first.click(); g.wait_for_timeout(200); g.click("#vx"); g.wait_for_timeout(300); chk("Close stops it", g.locator("iframe").count() == 0 and g.locator("dialog[open]").count() == 0)
    if SHOTS: g.screenshot(path=f"{SHOTS}/phone_2050.png", full_page=True)
    g.click("[data-tab=tom]"); g.wait_for_timeout(200); chk("tomorrow: all closed", g.locator(".show[data-st=wait]").count() == g.locator(".show").count() > 3)
    g.click("#lang"); g.wait_for_timeout(200); chk("English", "Hall 2" in g.inner_text("main")); chk("no script errors", not e, str(e))
    nxt = json.loads(json.dumps(D["days"][-1]["date"])); g, _ = page("ed", nxt + "T10:00"); chk("next morning: last night's shows still open", g.locator("[data-tab=last]").count() == 1); g.click("[data-tab=last]"); g.wait_for_timeout(200)
    chk("…every one of them", g.locator(".show[data-st=open],.show[data-st=now]").count() == g.locator(".show").count() > 5)
    for w in (320, 360, 768, 1024, 1366):
        g, _ = page("ed", day + "T20:50", w); over = g.evaluate("document.documentElement.scrollWidth-innerWidth"); small = g.evaluate("[...document.querySelectorAll('main button,main a.rem,header a,header button')].filter(x=>x.offsetHeight<44&&!x.closest('.note')).length")
        chk(f"{w}px fits, buttons ≥ 44 px", over <= 0 and small == 0, f"over {over}, small {small}")
        if SHOTS and w in (768, 1366): g.screenshot(path=f"{SHOTS}/w{w}.png", full_page=True)
    for role, n in (("ed", 1), ("reader", 0)):
        g, e = page(role, day + "T20:50", 390, "/#watch"); g.wait_for_timeout(1200)
        g.evaluate("()=>{const b=[...document.querySelectorAll('[data-v=watch],[data-view=watch]')].find(x=>x.offsetParent);b&&b.click()}"); g.wait_for_timeout(900)
        chk(f"Watch tonight, {role}: cinema link {'shown' if n else 'hidden'}", g.locator(".wv").count() == 1 and g.locator(".wcine").count() == n, f"wv {g.locator('.wv').count()} link {g.locator('.wcine').count()}")
        if SHOTS and n: g.locator(".wv").screenshot(path=f"{SHOTS}/watch.png")
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
