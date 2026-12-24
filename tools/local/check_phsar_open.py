"""24 Dec 21:54 (Mak): (1) install message at every visit from a browser; (2) smallest order = the editor's setting; (3) Home row: the shop's
full name first; (4) from Home to an offer: drawn at once, the tapped card first and whole, nothing jumps. No server needed.
Run: python3 tools/local/check_phsar_open.py docs [picture folder]"""
import functools, http.server, json, os, sys, threading, time
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOTS = sys.argv[2] if len(sys.argv) > 2 else None; O = "http://localhost:8000"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)).serve_forever, daemon=True).start()
fails = []
def chk(n, ok, x=""): print(("PASS " if ok else "FAIL ") + n, x); ok or fails.append(n)
now = int(time.time()); H = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
PIC = '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480"><rect width="640" height="480" fill="#a63"/></svg>'
def deal(i, **k): return {"id": i, "kind": "street", "title": f"ទំនិញ {i}", "price": "៛2,000", "price_num": 2000, "currency": "KHR", "area": "ទួលគោក", "place": "ផ្លូវ 138", "hours": "00:00-23:59", "photo": f"/m/{i}.jpg", "media_type": "image", "link": None, "status": "live",
    "created": now - 9000, "checked": now - 9000, "expires": now + 9e5, "seller": {"id": 5, "name": "Oudom"}, "shop": None, "can_order": True, "min_qty": 1, "max_qty": 10, "agreed": True, "phone": "012", **k}
DEALS = [deal(9 - i) for i in range(5)] + [deal(4, title="បង្អែម", shop_name="ពេញចិត្តលក់បង្អែម", link_owner="other", link_by="The Food Yummy", link="https://www.facebook.com/reel/1/"), deal(3, title="នំខេក", shop={"type": "page", "slug": "p1", "name": "ភីងខេក", "name_en": "Pink Cake", "logo": None})]
ME = {"id": 1, "name": "Mak", "adult": True, "setup": True, "phone": True, "editor": True}
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    def ctx(w, h=900, ua=None, slow=0, signed=True, init=None):
        c = b.new_context(viewport={"width": w, "height": h}, service_workers="block", **({"user_agent": ua} if ua else {})); st = {"slow": slow, "sent": []}
        def route(r):
            u = r.request.url
            if r.request.method == "OPTIONS": return r.fulfill(status=204, headers=H)
            if "/api/deals/settings" in u: st["sent"].append(json.loads(r.request.post_data)); return r.fulfill(json={"ok": True, "min_order": {"KHR": st["sent"][-1]["min_khr"], "USD": 0}}, headers=H)
            if "/api/deals" in u and r.request.method == "GET": time.sleep(st["slow"]); return r.fulfill(json={"deals": DEALS, "areas": ["ទួលគោក"], "editor": signed, "waiting": 0, "bot": "x_bot", "min_order": {"KHR": 0, "USD": 0}}, headers=H)
            if "/api/me" in u: return r.fulfill(json={"user": ME if signed else None, "posts": [], "pages": []}, headers=H)
            if "/api/feed" in u: return r.fulfill(json={"posts": [], "more": False}, headers=H)
            if "/m/" in u: return r.fulfill(body=PIC, content_type="image/svg+xml", headers=H)
            return r.continue_() if u.startswith(O) else r.abort()
        c.route("**/*", route)
        if signed: c.add_init_script("try{localStorage.setItem('kan_session','x')}catch(e){}")
        if init: c.add_init_script(init)
        return c, st
    TOP = "i=>{const e=document.getElementById('d'+i);if(!e)return null;const r=e.getBoundingClientRect(),h=document.querySelector('header').getBoundingClientRect(),q=e.querySelector('.ph').getBoundingClientRect();return {top:Math.round(r.top),head:Math.round(h.bottom),photoWhole:q.top>=h.bottom-1&&q.bottom<=innerHeight+1,first:e===document.querySelector('#list .card'),y:scrollY}}"
    for w, h in ((390, 844), (820, 1180), (1500, 900)):
        c, st = ctx(w, h); g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)[:200])); g.goto(O + "/"); g.wait_for_selector(".dlc", timeout=15000); g.wait_for_timeout(1000)
        T = g.locator(".dlc", has_text="ពេញចិត្ត").inner_text().split("\n"); chk(f"{w}: Home shows the shop's full name first, then the dish", T.index("ពេញចិត្តលក់បង្អែម") < T.index("បង្អែម"), T)
        chk(f"{w}: Page name first; no shop name → the dish", "ភីងខេក" in g.locator('.dlc[href="/deals/#d3"] .dlt').inner_text() and g.locator('.dlc[href="/deals/#d9"] .dlt').inner_text() == "ទំនិញ 9")
        if SHOTS: g.locator(".dls").screenshot(path=f"{SHOTS}/row{w}.png")
        # tap; the server needs 3 seconds; what does the reader see?
        st["slow"] = 3; c.add_init_script("window.J=[];document.addEventListener('DOMContentLoaded',()=>{const t0=performance.now();const f=()=>{const e=document.getElementById('d4');J.push([Math.round(performance.now()-t0),e?Math.round(e.getBoundingClientRect().top):null]);if(performance.now()-t0<6500)requestAnimationFrame(f)};f()})")
        g.evaluate("document.querySelector('.dlc[href=\"/deals/#d4\"]').click()"); g.wait_for_url("**/deals/**"); g.wait_for_selector("#d4", timeout=2000); x = g.evaluate(TOP, 4)
        chk(f"{w}: the tapped offer is there before the server answers", True); chk(f"{w}: it is the first card, photo whole, under the header", x["first"] and x["photoWhole"] and x["y"] == 0, x)
        g.wait_for_timeout(6500); J = g.evaluate("J"); seen = [a for a in J if a[1] is not None]; tops = sorted({a[1] for a in seen})
        chk(f"{w}: drawn at once, and nothing jumps afterwards", seen[0][0] < 500 and tops[-1] - tops[0] <= 60, [seen[0], tops])
        chk(f"{w}: the address still names the offer (to share it)", g.url.endswith("/deals/#d4"), g.url)
        chk(f"{w}: management came in with the fresh list", g.locator("#d4 .mgr").count() == 1 and g.evaluate(TOP, 4)["photoWhole"])
        if SHOTS: g.screenshot(path=f"{SHOTS}/open{w}.png")
        g.evaluate("scrollTo(0,900)"); g.wait_for_timeout(300); z = g.evaluate("(()=>{const h=document.querySelector('header').getBoundingClientRect();return {left:Math.round(h.bottom),tabs:document.getElementById('tabs').getBoundingClientRect().top>=0}})()")
        chk(f"{w}: scrolled → only the tabs stay on top", z["tabs"] and z["left"] <= 125, z)
        g.evaluate("location.hash='#d7'"); g.wait_for_timeout(3600); x = g.evaluate(TOP, 7); chk(f"{w}: another offer's link in the same window", x["first"] and x["photoWhole"], x)
        # the editor's setting
        st["slow"] = 0; g.click("[data-tab=all]"); g.wait_for_timeout(700); chk(f"{w}: setting: no limit", g.is_checked("#setb [value='0']") and not g.is_visible("#setb .setr"))
        g.check("#setb [value='1']"); g.fill("#setb [name=amt]", "8000"); g.click("#setb [type=submit]"); g.wait_for_timeout(700); chk(f"{w}: setting is sent", st["sent"] == [{"min_khr": 8000}], st["sent"])
        if SHOTS: g.screenshot(path=f"{SHOTS}/set{w}.png")
        g.locator("#d4 [data-act=edit]").click(); g.wait_for_timeout(300); chk(f"{w}: the offer's own smallest number is in its form", g.is_visible("[name=min_qty]"))
        chk(f"{w}: no sideways scroll, no errors", g.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0 and not errs, errs); c.close()
    # ---- install message
    BIP = "addEventListener('load',()=>setTimeout(()=>{const e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>{window.ASKED=(window.ASKED||0)+1;return Promise.resolve()};e.userChoice=Promise.resolve({outcome:window.OUT||'accepted'});dispatchEvent(e)},300))"
    for w in (390, 1500):
        for path in ("/", "/deals/"):
            c, _ = ctx(w, signed=False, init=BIP); g = c.new_page(); g.goto(O + path); g.wait_for_timeout(3500); X = g.locator(".insb"); bx = X.bounding_box() if X.count() else None
            chk(f"install {w} {path}: message with Mak's words", bx and "ដោយចុចប៊ូតុង Install" in X.inner_text() and bx["x"] >= 0 and bx["x"] + bx["width"] <= w and bx["y"] + bx["height"] <= 900, bx)
            if SHOTS and path == "/": g.screenshot(path=f"{SHOTS}/inst{w}.png")
            X.locator(".ix").click(); chk(f"install {w} {path}: ✕ closes", X.count() == 0); g.reload(); g.wait_for_timeout(3300); chk(f"install {w} {path}: not again in the same visit", g.locator(".insb").count() == 0)
            n = c.new_page(); n.goto(O + path); n.wait_for_timeout(3500); chk(f"install {w} {path}: again at the next visit", n.locator(".insb").count() == 1)
            n.locator(".insb .ib").click(); n.wait_for_timeout(400); chk(f"install {w} {path}: Install opens the browser's own window, then says done", n.evaluate("ASKED") == 1 and "✅" in n.locator(".insb").inner_text()); c.close()
    UA = {"iPhone": ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1", "Add to Home Screen"),
          "Facebook app": ("Mozilla/5.0 (Linux; Android 14; SM-A155F; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/140.0 Mobile Safari/537.36 [FB_IAB/FB4A;FBAV/480.0]", "Open in browser"),
          "Firefox": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0", "Chrome")}
    for n, (ua, word) in UA.items():
        c, _ = ctx(390, ua=ua, signed=False); g = c.new_page(); g.goto(O + "/"); g.wait_for_timeout(4500); g.locator(".insb .ib").click(); chk(f"install {n}: the steps", word in g.locator(".insb").inner_text(), g.locator(".insb .st").inner_text()[:90]); c.close()
    # no install window from the browser = installed already (24 Dec 22:41): says so, with «Open in app», once a day
    c, _ = ctx(1500, signed=False); g = c.new_page(); g.goto(O + "/"); g.wait_for_timeout(6500); X = g.locator(".insb"); chk("Chrome where it is installed already: says «Open in app»", X.count() == 1 and "Open in app" in X.inner_text() and X.locator(".ib").count() == 0)
    if SHOTS: g.screenshot(path=f"{SHOTS}/inst_has.png")
    X.locator(".ix").click(); g = c.new_page(); g.goto(O + "/deals/"); g.wait_for_timeout(6500); chk("… and not again the same day", g.locator(".insb").count() == 0); c.close()
    c, _ = ctx(1500, signed=False, init=BIP + ";const mm=matchMedia;window.matchMedia=q=>/standalone/.test(q)?{matches:true,addEventListener(){},addListener(){}}:mm.call(window,q)"); g = c.new_page(); g.goto(O + "/"); g.wait_for_timeout(4000); chk("inside the installed app: no message", g.locator(".insb").count() == 0); c.close()
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
