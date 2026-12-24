"""24 Dec (Mak): Phsar Thmei — a linked post alone makes an offer. The form (credit, shop, warning, Google Maps link), the card (picture, ▶,
player, "directions" first for cheap food), agreeing to orders, the smallest order, the Home strip filling the row.
Needs the local post server and Leaflet like check_deals.py. Run: python3 tools/local/check_phsar_link.py docs [picture folder]"""
import functools, hashlib, hmac, http.server, json, os, sys, threading, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOTS = sys.argv[2] if len(sys.argv) > 2 else None; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"; LF = "/tmp/lf/node_modules/leaflet/dist/"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})}
    return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h)))
def sign(tg, name, user):
    d = {"id": str(tg), "first_name": name, "username": user, "auth_date": str(int(time.time()))}
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), "\n".join(f"{k}={d[k]}" for k in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
s = int(time.time()) % 100000; T = f"បបរសណ្តែក {s}"; ed = sign(1001, "Mak", "mak"); call("/api/deals/settings", {"min_khr": 15000}, ed); call("/api/me/adult", {"adult": True}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)).serve_forever, daemon=True).start()
fails = []
def chk(n, ok, x=""): print(("PASS " if ok else "FAIL ") + n, x); ok or fails.append(n)
PIC = '<svg xmlns="http://www.w3.org/2000/svg" width="360" height="640"><rect width="360" height="640" fill="#a63"/><circle cx="180" cy="320" r="90" fill="#fec"/></svg>'
OKL, BAD = "https://www.facebook.com/reel/1474160440998338/", "https://www.facebook.com/reel/1654109262568211"
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    def page(token, w):
        c = b.new_context(viewport={"width": w, "height": 900}, service_workers="block"); g = c.new_page(); g.errs = []; g.taps = []; g.on("pageerror", lambda e: g.errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if r.request.method == "OPTIONS": return r.fulfill(status=204, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, content-type, x-telegram-init", "Access-Control-Allow-Methods": "GET, POST"})
            if "/tap" in u: g.taps.append(r.request.post_data)
            if "/api/fb?" in u: return r.fulfill(json={"code": 400, "thumb": None} if "1654109262568211" in u else {"code": 200, "thumb": "https://x.fbcdn.net/a.jpg", "w": 360, "h": 640}, headers={"Access-Control-Allow-Origin": "*"})
            if "/api/maplink" in u: return r.fulfill(json={"lat": 11.5563, "lon": 104.9012} if "abc" in u else {"lat": None, "lon": None, "name": "ពេញចិត្តលក់បង្អែម, Street 138"}, headers={"Access-Control-Allow-Origin": "*"})
            if "fbcdn" in u: return r.fulfill(body=PIC, content_type="image/svg+xml")
            if "facebook.com/plugins" in u: return r.fulfill(body="<body style='background:#234;color:#fff'>player", content_type="text/html")
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):], headers={**r.request.headers, "origin": "https://taprom.com"}), headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*", "Content-Type": "application/json"})
            if "leaflet" in u: return r.fulfill(path=LF + ("leaflet.css" if u.endswith("css") else "leaflet.js"))
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        c.route("**/*", route)
        if token: c.add_init_script(f"try{{localStorage.setItem('kan_session','{token}')}}catch(e){{}}")
        return g
    for w in (390, 1200):
        t = f"{T}-{w}"; g = page(ed, w); g.goto("http://localhost:8000/deals/"); g.wait_for_timeout(1500); g.click("#post"); g.wait_for_timeout(500)
        g.fill("#link", BAD); g.wait_for_timeout(1300); chk(f"{w}: blocked video is told in the form", g.locator("#lkWarn .fwarn").count() == 1)
        for k, v in {"title": t, "price_num": "2000", "place": "ខាងលិចផ្សារ ផ្លូវ 138"}.items(): g.fill(f"[name={k}]", v)
        g.select_option("#area", index=4); g.click("#send"); g.wait_for_timeout(700); chk(f"{w}: a blocked video alone cannot be posted", "មិនអាចបង្ហាញ" in g.inner_text("#err"), g.inner_text("#err"))
        g.fill("#link", OKL); g.wait_for_timeout(1200); chk(f"{w}: a public video clears the warning", g.locator("#lkWarn .fwarn").count() == 0)
        g.check("[name=link_owner][value=other]"); g.click("#send"); g.wait_for_timeout(500); chk(f"{w}: credit and shop name are asked", "ម្ចាស់ការផុស" in g.inner_text("#err"))
        g.fill("[name=link_by]", "The Food Yummy"); g.fill("[name=shop_name]", "ពេញចិត្តលក់បង្អែម"); g.fill("[name=orders_tg]", ""); g.fill("[name=phone]", "")
        g.fill("#latlon", "https://maps.app.goo.gl/abc?g_st=ic"); g.press("#latlon", "Tab"); g.wait_for_timeout(900); chk(f"{w}: a Google Maps link becomes a place", g.input_value("#latlon").startswith("11.5563"), g.input_value("#latlon"))
        if w > 900: g.fill("#latlon", "https://maps.app.goo.gl/v9Y?g_st=ic"); g.press("#latlon", "Tab"); g.wait_for_timeout(900); chk("a phone map link without numbers: the shop's name is shown", "138" in g.inner_text("#mapOk"))
        if SHOTS: g.evaluate("document.querySelector('#link').scrollIntoView()"); g.screenshot(path=f"{SHOTS}/form{w}.png")
        g.fill("[name=hours]", "00:00-23:59"); g.click("#send"); g.wait_for_timeout(1800); chk(f"{w}: posted with only the link", not g.evaluate("document.getElementById('dlg').open"), g.inner_text("#err"))
        # a reader
        r = page(None, w); r.goto("http://localhost:8000/deals/"); r.wait_for_timeout(2500); C = r.locator("article.card", has_text=t)
        C.scroll_into_view_if_needed(); r.wait_for_timeout(1200)
        chk(f"{w}: picture of the linked post, credit, shop", C.locator(".ph img").count() == 1 and "The Food Yummy" in C.inner_text() and "ពេញចិត្តលក់បង្អែម" in C.inner_text())
        chk(f"{w}: no ordering before the shop agreed; directions is the main button", C.locator(".acts a").count() == 1 and "ទៅទីតាំង" in C.locator(".acts .order").inner_text() and ("11.5563" if w < 900 else "maps.app.goo.gl/v9Y") in C.locator(".acts .order").get_attribute("href"))
        if SHOTS: C.screenshot(path=f"{SHOTS}/card{w}.png")
        C.locator("[data-play]").click(); r.wait_for_timeout(900); f = C.locator(".ph iframe"); bx = f.bounding_box()
        chk(f"{w}: ▶ opens the app's player upright, tap counted", "plugins/video.php" in f.get_attribute("src") and bx["height"] > bx["width"] * 1.5 and any("play" in (x or "") for x in r.taps), bx)
        chk(f"{w}: no sideways scroll, no errors", r.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0 and not r.errs and not g.errs, r.errs + g.errs)
        # the shop agrees
        did = next(d["id"] for d in call("/api/deals")["deals"] if d["title"] == t); call(f"/api/deals/{did}", {"action": "agree", "phone": "012000111"}, ed)
        r.goto("about:blank"); time.sleep(1); r.goto(f"http://localhost:8000/deals/?x={w}#d{did}"); r.wait_for_timeout(2500); C = r.locator(f"#d{did}")
        chk(f"{w}: agreed → order from 8, directions still first", "៨" in C.locator("[data-tap=order]").inner_text() and "ទៅទីតាំង" in C.locator(".acts .order").inner_text(), C.locator(".acts").inner_text().replace("\n", " "))
        r.goto(f"http://localhost:8000/deals/order.html?d={did}"); r.wait_for_timeout(2000); q = r.locator(".qty button").all_inner_texts()
        chk(f"{w}: order form starts at 8, total 20,000", q[0] == "៨" and len(q) == 6 and "20,000" in r.inner_text(".tot"), [q, r.inner_text(".tot")])
        chk(f"{w}: order page shows the picture and the shop", r.locator("#th img").count() == 1 and "ពេញចិត្ត" in r.inner_text(".deal"))
        if SHOTS: r.screenshot(path=f"{SHOTS}/order{w}.png", full_page=True)
        # Home strip (editor)
        for n in (3, 2, 9):
            h = page(ed, 1500 if w > 900 else 390); D = [d for d in call("/api/deals")["deals"] if d["link"] == OKL and not d["photo"]][:1] * n
            D = [{**d, "id": 5000 + i, "title": f"{d['title']} {i}"} for i, d in enumerate(D)]; h.context.route("**/api/deals", (lambda D: lambda r: r.fulfill(json={"deals": D}, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}))(D))
            h.goto("http://localhost:8000/"); h.wait_for_selector(".dlc", timeout=15000); h.wait_for_timeout(1800)
            z = h.evaluate("(()=>{const r=document.querySelector('.dlrow'),c=[...r.children],L=c[c.length-1].getBoundingClientRect(),R=r.getBoundingClientRect();return {gap:Math.round(R.right-16-L.right),w:c[0].offsetWidth,pics:r.querySelectorAll('.dlp img').length,scroll:r.scrollWidth>r.clientWidth}})()")
            chk(f"Home {h.viewport_size['width']}: {n} offers", z["pics"] == n and (abs(z["gap"]) <= 2 or z["scroll"]) and not h.errs, [z, h.errs])
            if SHOTS and n == 3: h.locator(".dls").screenshot(path=f"{SHOTS}/strip{w}.png")
            h.close()
        call(f"/api/deals/{did}", {"action": "remove"}, ed)
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
