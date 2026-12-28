"""24 Dec 17:10 (Mak): Phsar Thmei posting management — edit, pause, sold, renew, take down, delete, the lists, on phone and computer.
Needs the local post server like check_deals.py. Run: python3 tools/local/check_phsar_manage.py docs [picture folder]"""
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
s = int(time.time()) % 100000; T = f"បបរសណ្តែក {s}"; ed = sign(1001, "Mak", "mak"); call("/api/me/adult", {"adult": True}, ed); seller = sign(884000 + s, "Bong Srey", f"srey{s}"); call("/api/me/adult", {"adult": True}, seller)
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
    def menu(g, i): g.wait_for_load_state("networkidle"); g.locator(f"#d{i} details.mm summary").click(); g.wait_for_timeout(250); assert g.locator(f"#d{i} details.mm[open]").count() == 1, "menu did not open"
    def act(g, i, a): g.locator(f"#d{i} [data-act={a}]").first.click(); g.wait_for_timeout(1300)
    U = "http://localhost:8000/deals/"
    base = {"title": T, "price_num": 5000, "currency": "KHR", "area": "ទួលគោក", "place": "ក្បែរផ្សារ", "phone": "012345678", "hours": "00:00-23:59", "link": OKL, "days": 5}
    for w in (390, 1200):
        t = f"{T}-{w}"; i = call("/api/deals", {**base, "title": t}, seller)["deal"]["id"]
        e = page(ed, w); e.goto(U); e.wait_for_timeout(1500); chk(f"{w}: editor sees how many wait", e.locator(".cnt").count() == 1, e.inner_text("#tabs").replace("\n", " "))
        e.click("[data-tab=review]"); e.wait_for_timeout(1300); act(e, i, "approve")
        # the seller
        g = page(seller, w); g.goto(U + "#mine"); g.wait_for_timeout(1800); R = g.locator(f"#d{i}")
        chk(f"{w}: «របស់ខ្ញុំ» lists it with its state and days", "កំពុងបង្ហាញ" in R.inner_text() and "ថ្ងៃ" in R.inner_text() and R.locator(".ph img").count() == 1, R.inner_text().replace("\n", " ")[:150])
        chk(f"{w}: Mak's words after a price check", "✓ ផ្ទៀតផ្ទាត់តម្លៃរួចរាល់" in R.inner_text())
        act(g, i, "edit"); chk(f"{w}: the form opens filled in", g.input_value("[name=title]") == t and g.input_value("[name=price_num]") == "5000" and g.input_value("#link") == OKL and g.input_value("#area") == "ទួលគោក" and "កែសម្រួល" in g.inner_text("#fTitle") and g.input_value("#days") == "" and "រក្សាទុក" == g.inner_text("#send"))
        if SHOTS: g.screenshot(path=f"{SHOTS}/edit{w}.png")
        g.fill("[name=price_num]", "6500"); g.click("#send"); g.wait_for_timeout(1500); chk(f"{w}: a new price shows at once", "6,500" in R.inner_text() and "កំពុងបង្ហាញ" in R.inner_text() and not g.evaluate("document.getElementById('dlg').open"), g.inner_text("#err"))
        act(g, i, "edit"); g.fill("[name=title]", t + " ថ្មី"); g.click("#send"); g.wait_for_timeout(1500); chk(f"{w}: a member's new name waits for a check", "រង់ចាំ" in R.inner_text())
        # the editor takes it down with a reason
        e.on("dialog", lambda d: d.accept("តម្លៃមិនត្រឹមត្រូវ")); e.click("[data-tab=all]"); e.wait_for_timeout(1300); menu(e, i)
        bx = e.locator(f"#d{i} details.mm>div").bounding_box(); chk(f"{w}: the ⋯ menu is inside the screen", bx["x"] >= 0 and bx["x"] + bx["width"] <= w, bx)
        if SHOTS: e.screenshot(path=f"{SHOTS}/all{w}.png")
        act(e, i, "reject"); g.reload(); g.wait_for_timeout(1800); chk(f"{w}: the seller reads the reason", "តម្លៃមិនត្រឹមត្រូវ" in R.inner_text() and "ដកចេញ" in R.inner_text())
        menu(e, i); act(e, i, "approve"); act(e, i, "edit"); e.fill("[name=title]", t); e.click("#send"); e.wait_for_timeout(1500); chk(f"{w}: the editor's edit shows at once", "កំពុងបង្ហាញ" in e.locator(f"#d{i}").inner_text() and t in e.locator(f"#d{i}").inner_text())
        # pause, back, sold, renew
        g.reload(); g.wait_for_timeout(1800); menu(g, i); act(g, i, "pause"); chk(f"{w}: paused", "ផ្អាក" in R.inner_text()); act(g, i, "resume"); chk(f"{w}: shown again", "កំពុងបង្ហាញ" in R.inner_text())
        menu(g, i); act(g, i, "sold"); chk(f"{w}: sold", "លក់អស់" in R.inner_text()); act(g, i, "resume"); menu(g, i); act(g, i, "renew"); chk(f"{w}: renewed 30 days", "៣០ ថ្ងៃ" in R.inner_text(), R.inner_text().replace("\n", " ")[:80])
        # search and state chips
        e.click("[data-tab=all]"); e.wait_for_timeout(1200)
        if e.locator("#mq").count(): e.fill("#mq", t); e.wait_for_timeout(300); chk(f"{w}: search finds one", e.locator("article.mrow").count() == 1); chk(f"{w}: the found word is yellow", e.evaluate("!!CSS.highlights.get('found')"))
        # a reader has no buttons
        r = page(None, w); r.goto(U); r.wait_for_timeout(2000); chk(f"{w}: readers see no management", r.locator(f"#d{i}").count() == 1 and r.locator(".mgr").count() == 0 and "ទៅទីតាំង" in r.locator(f"#d{i} .acts").inner_text())
        # delete: second tap
        menu(g, i); g.locator(f"#d{i} [data-act=delete]").click(); g.wait_for_timeout(400); chk(f"{w}: delete asks for a second tap", "ចុចម្ដងទៀត" in g.locator(f"#d{i} [data-act=delete]").inner_text() and R.count() == 1)
        g.locator(f"#d{i} [data-act=delete]").click(); g.wait_for_timeout(1500); chk(f"{w}: deleted", R.count() == 0)
        # the editor posts: directly, or kept for a check; a Page link alone is refused
        e.click("#post"); e.wait_for_timeout(600); chk(f"{w}: a new form is empty", e.input_value("[name=title]") == "" and "ផុសការផ្តល់ជូន" in e.inner_text("#fTitle") and e.locator("#days option").count() == 30 and e.is_visible("#holdRow"))
        e.fill("#link", "https://www.facebook.com/thepinkcakecambodia"); e.fill("[name=title]", t + "k"); e.fill("[name=price_num]", "9000"); e.fill("[name=place]", "ផ្លូវ 1"); e.fill("[name=phone]", "012345678"); e.select_option("#area", index=3); e.click("#send"); e.wait_for_timeout(600)
        chk(f"{w}: a Page link is explained", "មិនមែនការផុស" in e.inner_text("#err"), e.inner_text("#err")); e.fill("#link", OKL); e.check("[name=hold]"); e.click("#send"); e.wait_for_timeout(1800)
        n = e.locator("article.card", has_text=t + "k"); chk(f"{w}: kept in «រង់ចាំពិនិត្យ»", n.count() == 1 and "រង់ចាំ" in n.inner_text(), e.inner_text("#err"))
        k = n.get_attribute("id")[1:]; act(e, k, "approve"); call(f"/api/deals/{k}", {"action": "delete"}, ed)
        # a shop's Page link with a photo: no ▶, no empty player; Facebook photo post and ✕
        import re as _re
        v = page(ed, w); D = dict(call("/api/deals")["deals"][0]) if call("/api/deals")["deals"] else {**base, "id": 1}
        D.update(id=77, title="នំខេក", photo="/m/x.jpg", media_type="image", link="https://www.facebook.com/thepinkcakecambodia", link_owner="own", status="live", expires=2e9, created=1.79e9, checked=1.79e9, price="៛20,000", seller={"id": 5, "name": "Oudom"}, shop=None)
        v.context.route(_re.compile("/api/deals\\?which=live"), lambda r: r.fulfill(json={"deals": [D, {**D, "id": 78, "link": "https://www.facebook.com/x/posts/pfbid0abc"}, {**D, "id": 79, "link": OKL}], "areas": [], "editor": False}, headers={"Access-Control-Allow-Origin": "*"}))
        v.goto(U); v.wait_for_timeout(1800); chk(f"{w}: a shop's Page: link only, no player", v.locator("#d77 .lkp").count() == 0 and "ទំព័រហាង" in v.locator("#d77").inner_text() and v.locator("#d78 .lkp").count() == 1)
        h0 = v.locator("#d79 .ph").bounding_box()["height"]; v.locator("#d79 .lkp").click(); v.wait_for_timeout(700); v.locator("#d79 .pclose").click(); v.wait_for_timeout(300)
        chk(f"{w}: ✕ closes the player, the card is as before", abs(v.locator("#d79 .ph").bounding_box()["height"] - h0) < 1 and v.locator("#d79 .lkp").count() == 1 and v.locator("#d79 iframe").count() == 0)
        chk(f"{w}: no sideways scroll, no errors", all(x.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0 for x in (e, g, v)) and not (e.errs + g.errs + r.errs + v.errs), e.errs + g.errs + r.errs + v.errs)
        for x in (e, g, r, v): x.close()
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
