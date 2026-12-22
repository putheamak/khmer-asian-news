"""22 Dec 21:52 (Mak's videos): the side menu scrolls on a short tablet screen (nothing cut); «ផ្សារថ្មី / Phsar Thmei»
(Central Market icon) and «សួរតាព្រហ្ម» (National Museum icon) for the editor, also in the phone's bottom bar with
«ច្រើនទៀត» for the rest; readers' bottom bar unchanged; the Ask page follows dark mode and fits above the keyboard.
Needs the local post server + tools/local/fakegem.py. Run: python3 tools/local/check_nav_phsar.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"}, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
ed = sign(1001, "Mak"); reader = sign(898000 + int(time.time()) % 9999, "Reader")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w, h, url="http://localhost:8000/index.html", dark=False, phone=False):
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=phone, has_touch=phone, service_workers="block", color_scheme="dark" if dark else "light")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto(url, wait_until="load"); pg.wait_for_timeout(2500)
        return pg, errs
    # tablet landscape, short screen (Mak's video 3): the menu scrolls; the last item and the logo can both be seen
    pt, e1 = page(ed, 1280, 600)
    nav = pt.locator("nav.nav")
    chk("tablet: the side menu can scroll", pt.evaluate("(n=>n.scrollHeight>n.clientHeight&&getComputedStyle(n).overflowY==='auto')(document.querySelector('nav.nav'))"))
    pt.evaluate("document.querySelector('nav.nav').scrollTop=9999"); pt.wait_for_timeout(200)
    last = pt.locator("#navItems a[href='/ask/']")
    chk("tablet: «សួរតាព្រហ្ម» fully visible after scrolling the menu", last.is_visible() and pt.evaluate("(e=>{const r=e.getBoundingClientRect();return r.bottom<=innerHeight})(document.querySelector(\"#navItems a[href='/ask/']\"))"))
    pt.evaluate("document.querySelector('nav.nav').scrollTop=0"); pt.wait_for_timeout(200)
    chk("tablet: the logo «តាព្រហ្ម» is not cut at the top", pt.evaluate("document.querySelector('nav .brand').getBoundingClientRect().top>=0"))
    names = pt.inner_text("#navItems")
    chk("menu: «ផ្សារថ្មី» replaces «ការផ្តល់ជូន»", ("ផ្សារថ្មី" in names or "Phsar Thmei" in names) and "ការផ្តល់ជូន" not in names and "Deals" not in names, names[-80:])
    chk("menu: new icons (Central Market dome, Museum roof)", pt.locator("#navItems a[href='/deals/'] svg path").count() == 9 and pt.locator("#navItems a[href='/ask/'] svg path").count() == 11)
    pt.screenshot(path="/tmp/tablet_menu.png")
    # phone, editor
    pe, e2 = page(ed, 390, 844, phone=True)
    bot = pe.locator("#bottom")
    chk("phone (editor): Phsar Thmei and Ask in the bottom bar", bot.locator("a[href='/deals/']").count() == 1 and bot.locator("a[href='/ask/']").count() == 1)
    n = pe.evaluate("[...document.querySelectorAll('#bottom > .ni')].length")
    w = pe.evaluate("Math.min(...[...document.querySelectorAll('#bottom > .ni')].map(e=>e.getBoundingClientRect().width))")
    chk("phone (editor): 7 buttons, each wide enough to tap (≥ 44 px)", n == 7 and w >= 44, (n, w))
    bot.locator("[data-a=bmore]").click(); pe.wait_for_timeout(300)
    chk("phone (editor): «ច្រើនទៀត» opens the rest (topic feeds, trips, saved, moderation)", pe.is_visible("#bmore") and pe.locator("#bmore [data-view]").count() == 4)
    pe.locator("#bmore [data-view=saved]").click(); pe.wait_for_timeout(600)
    chk("phone (editor): a «ច្រើនទៀត» item opens its page and the sheet closes", not pe.is_visible("#bmore") and pe.evaluate("document.querySelector('[data-view=saved][aria-current=true]')!==null"))
    pe.screenshot(path="/tmp/phone_bar.png")
    pr, e3 = page(reader, 390, 844, phone=True)
    # 23 Dec (Mak approved): readers get 5 labelled buttons + «ច្រើនទៀត» (topic feeds, trips); no Phsar/Ask yet
    chk("phone (reader): 6 labelled buttons incl. «ច្រើនទៀត», no Phsar/Ask", pr.evaluate("document.querySelectorAll('#bottom > .ni').length") == 6 and pr.locator("#bottom a[href='/deals/']").count() == 0 and pr.locator("#bottom [data-a=bmore]").count() == 1)
    labels = pr.evaluate("[...document.querySelectorAll('#bottom > .ni .bl')].map(e=>e.offsetWidth>0?e.innerText:'')")
    chk("phone (reader): every button shows its word", len(labels) == 6 and all(labels), labels)
    chk("phone (reader): no label cut (fits its button)", pr.evaluate("[...document.querySelectorAll('#bottom > .ni .bl')].every(e=>e.scrollWidth<=e.clientWidth+1)"))
    pr.locator("#bottom [data-a=bmore]").click(); pr.wait_for_timeout(300)
    chk("phone (reader): «ច្រើនទៀត» has topic feeds and trips", pr.locator("#bmore [data-view=feeds]").count() == 1 and pr.locator("#bmore [data-view=trips]").count() == 1)
    pr.screenshot(path="/tmp/phone_reader.png")
    # 23 Dec: radar outlet lists folded into «N ប្រភព ›»
    pr.keyboard.press("Escape"); pr.evaluate("document.querySelector('#bottom [data-view=talk]').click()"); pr.wait_for_timeout(2500)
    f = pr.locator("details.rfold").first
    chk("radar story: outlets folded into «N ប្រភព ›», list hidden", f.count() == 1 and not f.locator(".rrefs").is_visible() and "ប្រភព" in f.locator("summary").inner_text(), f.locator("summary").inner_text() if f.count() else "")
    url0 = pr.url
    f.locator("summary").click(); pr.wait_for_timeout(500)
    chk("tap opens the outlet list right there (Mak's video: it opened the story instead)", f.locator(".rrefs a").first.is_visible() and pr.evaluate("document.body.dataset.view") == "talk" and pr.url == url0)
    h = pr.evaluate("document.querySelector('details.rfold>summary').getBoundingClientRect().height")
    chk("the «N ប្រភព» row is big enough to tap (≥ 48 px)", h >= 48, h)
    f.locator("summary").click(); pr.wait_for_timeout(300)
    chk("tap again folds it", not f.locator(".rrefs").is_visible())
    pr.screenshot(path="/tmp/rfold.png")
    # the Ask page: dark mode, the input stays visible with a short (keyboard) screen
    pa, e4 = page(ed, 800, 1280, url="http://localhost:8000/ask/", dark=True, phone=True)
    bg = pa.evaluate("getComputedStyle(document.querySelector('header')).backgroundColor")
    chk("Ask (dark mode): header is dark, not white", bg not in ("rgb(255, 255, 255)",), bg)
    chk("Ask: back arrow to the app and the Museum icon", pa.locator("header a.bk[href='/']").count() == 1 and pa.locator("h1 svg path").count() == 11)
    pa.set_viewport_size({"width": 800, "height": 600}); pa.wait_for_timeout(300)        # keyboard open
    chk("Ask with the keyboard open: header and question box both on screen", pa.evaluate("document.querySelector('header').getBoundingClientRect().top>=0 && document.querySelector('#f').getBoundingClientRect().bottom<=innerHeight+1"))
    pa.locator("#ex button").nth(1).click(); pa.wait_for_timeout(2000)
    pa.fill("#q", "Where is the Central Market in Phnom Penh?"); pa.keyboard.press("Enter"); pa.wait_for_timeout(2000)
    pa.fill("#q", "What is it called in Khmer?"); pa.keyboard.press("Enter"); pa.wait_for_timeout(2000)
    chk("Ask: a follow-up question is understood (conversation memory)", "✓" in pa.locator(".msg.bot").last.inner_text(), pa.locator(".msg.bot").last.inner_text()[:100])
    chk("Ask: the start of the newest answer is on screen", pa.evaluate("(()=>{const m=document.querySelector('main').getBoundingClientRect(),a=[...document.querySelectorAll('.msg.bot')].pop().getBoundingClientRect();return a.top>=m.top&&a.top<m.bottom-40})()"))
    pa.screenshot(path="/tmp/ask_dark.png")
    # 23 Dec: Phsar Thmei, order form and Order Desk follow dark mode too
    e5 = []
    for path, sel in [("deals/", "header"), ("deals/desk.html", "header"), ("deals/order.html?d=1", "body")]:
        pd, ee = page(ed, 412, 900, url="http://localhost:8000/" + path, dark=True, phone=True); e5 += ee
        bg = pd.evaluate(f"getComputedStyle(document.querySelector('{sel}')).backgroundColor")
        chk(f"{path} (dark mode): not white", bg != "rgb(255, 255, 255)", bg)
        pd.screenshot(path=f"/tmp/dark_{path.split('/')[1].split('.')[0] or 'deals'}.png")
    errs = e1 + e2 + e3 + e4 + e5
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
