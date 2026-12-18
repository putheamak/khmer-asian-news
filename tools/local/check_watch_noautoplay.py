"""18 Dec (Mak): nothing in Watch tonight plays until someone presses ▶, and leaving Watch / the browser tab stops it.
Run: python3 tools/local/check_watch_noautoplay.py docs   (no server needed; uses docs/watch.json)"""
import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
PLAYERS = "()=>[...document.querySelectorAll('iframe')].filter(f=>/youtube|archive\\.org/.test(f.src)).length"
fails = []
def chk(label, got, want):
    print(f"{label}: {got}" + ("" if got == want else f"   <-- want {want}"))
    if got != want: fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    for size, vp in (("phone", {"width": 412, "height": 915}), ("computer", {"width": 1366, "height": 900})):
        print("==", size)
        ctx = b.new_context(viewport=vp, service_workers="block"); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://localhost:8000") else r.fulfill(status=200, body="", content_type="text/html"))
        pg.goto("http://localhost:8000/index.html"); pg.wait_for_timeout(2500)
        pg.evaluate("()=>document.querySelector('[data-view=watch]').click()"); pg.wait_for_timeout(1500)
        chk("opened Watch, players", pg.evaluate(PLAYERS), 0)
        if size == "computer":
            pg.hover(".wplay"); pg.wait_for_timeout(2000); chk("mouse over a card 2 s, players", pg.evaluate(PLAYERS), 0)
        pg.click(".whero [data-a=ep][data-n='1']"); pg.wait_for_timeout(500); chk("tap episode 1 (not playing), players", pg.evaluate(PLAYERS), 0)
        pg.click(".whero [data-a=play]"); pg.wait_for_timeout(800); chk("press ▶, players", pg.evaluate(PLAYERS), 1)
        pg.click(".whero [data-a=ep][data-n='2']"); pg.wait_for_timeout(500); chk("while playing tap episode 2, players", pg.evaluate(PLAYERS), 1)
        pg.evaluate("()=>document.querySelector('[data-view=home]').click()"); pg.wait_for_timeout(1200)
        chk("went to Home (Watch kept hidden for Back), players", pg.evaluate(PLAYERS), 0)
        pg.go_back(); pg.wait_for_timeout(1200); chk("Back to Watch, players", pg.evaluate(PLAYERS), 0)
        pg.click(".whero [data-a=play]"); pg.wait_for_timeout(800)
        pg.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))}"); pg.wait_for_timeout(500)
        chk("browser tab hidden while playing, players", pg.evaluate(PLAYERS), 0)
        pg.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))}"); pg.wait_for_timeout(1500)
        chk("back to the tab, players", pg.evaluate(PLAYERS), 0)
        chk("page errors", errs, [])
        ctx.close()
    b.close()
srv.shutdown(); print("FAIL: " + ", ".join(fails) if fails else "OK"); sys.exit(1 if fails else 0)
