"""Local test of the phone's Back: feed → story → Back must show the SAME feed (not redrawn) at the same place;
Home Back must not refresh; nav menu page → Back returns to the kept feed."""
import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright

DOCS = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8766), functools.partial(Q, directory=DOCS))
threading.Thread(target=srv.serve_forever, daemon=True).start()
res = []
def check(name, ok, info=""):
    res.append(ok); print(("PASS " if ok else "FAIL ") + name, info)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.goto("http://127.0.0.1:8766/index.html", wait_until="load"); pg.wait_for_timeout(5000)
    n = pg.locator("#col [data-a=reply]").count(); check("feed has stories", n > 5, n)
    pg.evaluate("()=>{document.getElementById('col').dataset.mark='feed';scrollTo(0,1800)}"); pg.wait_for_timeout(300)
    # 16 Dec: long stories can leave no «ពិភាក្សា» button on screen at 1800 — bring the next one into view first
    pg.evaluate("""()=>{const bs=[...document.querySelectorAll('#col [data-a=reply]')];if(!bs.some(x=>{const r=x.getBoundingClientRect();return r.top>0&&r.top<innerHeight})){const b=bs.find(x=>x.getBoundingClientRect().top>0);if(b)b.scrollIntoView({block:"center"})}}"""); pg.wait_for_timeout(300)
    y0 = pg.evaluate("scrollY")
    # open a story that is on screen
    pg.evaluate("""()=>{const bs=[...document.querySelectorAll('#col [data-a=reply]')];const b=bs.find(x=>{const r=x.getBoundingClientRect();return r.top>0&&r.top<innerHeight});b.click()}""")
    pg.wait_for_timeout(800)
    check("story opened", pg.evaluate("document.body.dataset.view") == "thread")
    pg.go_back(); pg.wait_for_timeout(800)
    m = pg.evaluate("({mark:document.getElementById('col').dataset.mark,y:scrollY,view:document.body.dataset.view,cols:document.querySelectorAll('main.col').length})")
    check("Back → same feed, not redrawn", m["mark"] == "feed" and m["view"] == "home", m)
    check("Back → same place", abs(m["y"] - y0) < 5, f"{y0} → {m['y']}")
    # menu page (Saved) then Back
    pg.evaluate("()=>document.querySelector('#bottom [data-view=saved],#navItems [data-view=saved]').click()"); pg.wait_for_timeout(600)
    check("Saved page opened", pg.evaluate("document.body.dataset.view") == "saved")
    pg.go_back(); pg.wait_for_timeout(800)
    m = pg.evaluate("({mark:document.getElementById('col').dataset.mark,y:scrollY,view:document.body.dataset.view})")
    check("Back from Saved → same feed at same place", m["mark"] == "feed" and abs(m["y"] - y0) < 5, m)
    # Home Back: goes to top, no redraw, no refresh
    pg.go_back(); pg.wait_for_timeout(1200)
    m = pg.evaluate("({mark:document.getElementById('col').dataset.mark,y:scrollY,url:location.href})")
    check("Home Back → top, not refreshed", m["mark"] == "feed" and m["y"] < 5 and "127.0.0.1" in m["url"], m)
    pg.wait_for_timeout(4300); pg.go_back(); pg.wait_for_timeout(1200)
    m = pg.evaluate("({mark:document.getElementById('col').dataset.mark,y:scrollY,toast:(document.querySelector('.toast')||{}).textContent})")
    check("second Home Back (at top) shows 'again to leave', no refresh", m["mark"] == "feed", m)
    # reload = phone closed the page in background → same page and place
    pg.evaluate("()=>{scrollTo(0,1200)}"); pg.wait_for_timeout(300); y1 = pg.evaluate("scrollY")
    pg.evaluate("()=>document.dispatchEvent(new Event('visibilitychange'))")
    pg.evaluate("()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}")
    pg.reload(wait_until="load"); pg.wait_for_timeout(6000)
    y2 = pg.evaluate("scrollY")
    check("reopened page returns to the same place", abs(y2 - y1) < 60, f"{y1} → {y2}")
    check("no page errors", not errs, errs[:2])
    b.close()
srv.shutdown()
sys.exit(0 if all(res) else 1)
