"""24 Dec 22:23 (Mak): the buyer's order invoice. Order form has «ត្រឡប់ទៅផ្សារថ្មី» and «បោះបង់» (what was typed is kept);
after ordering: a big number 1–100, dish × quantity, price, total; it stays on this device, a small button on Home and Phsar
opens it again and tells of a change; the buyer can cancel (two taps) until the seller has agreed; the desk sees the same number.
Needs the local post server and Leaflet like check_deals.py; it places 4 orders and the server allows 10 an hour, so on a second run first:
  npx wrangler d1 execute khmerasian --local --command "UPDATE orders SET created=created-7200"   Run: python3 tools/local/check_invoice.py docs [picture folder]"""
import sys, os, re, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"; S = "http://localhost:8000"
LF = "/tmp/lf/node_modules/leaflet/dist/"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name, user):
    d = {"id": str(tg), "first_name": name, "username": user, "auth_date": str(int(time.time()))}
    c = "\n".join(f"{k}={d[k]}" for k in sorted(d)); d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), c.encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
s = int(time.time()) % 100000; T = f"បង្អែម {s}"
seller = sign(830000 + s, "Sweet", f"sweet{s}"); ed = sign(1001, "Mak", "mak")
call("/api/me/adult", {"adult": True}, seller)
did = call("/api/deals", {"title": T, "price_num": 8000, "currency": "KHR", "area": "ទួលគោក", "place": "ផ្លូវ 315", "orders_tg": "sweet_shop", "days": 3, "link": "https://www.tiktok.com/@shop/video/777", "link_owner": "own"}, seller)["deal"]["id"]
call(f"/api/deals/{did}", {"action": "approve"}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome") if os.path.exists("/usr/bin/google-chrome") else p.chromium.launch()
    errs = []
    def route(r):
        u = r.request.url
        if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
        if "/leaflet/1.9.4/" in u:
            f = u.split("/leaflet/1.9.4/", 1)[1].split("?")[0].replace(".min", ""); return r.fulfill(path=LF + f) if os.path.exists(LF + f) else r.abort()
        return r.continue_() if u.startswith(S) else r.abort()
    for w, h, mob in ((360, 780, True), (1280, 800, False)):
        N = "phone" if mob else "computer"
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.route("**/*", route)
        shot = lambda n, full=False: PIC and pg.screenshot(path=f"{PIC}/{N}_{n}.png", full_page=full)
        fits = lambda: pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
        pg.goto(f"{S}/deals/order.html?d={did}"); pg.wait_for_selector("#f")
        chk(f"{N}: form has «back» on top and «cancel» under the order button", pg.locator(".bk").is_visible() and pg.locator("#send + #drop").count() == 1)
        pg.fill("input[name=phone]", "012 345 678"); pg.select_option("select[name=area]", "ចំការមន"); pg.fill("input[name=address]", "ផ្ទះ 5 ផ្លូវ 271")
        shot("1form", True); pg.click("#drop"); pg.wait_for_url(re.compile(r"/deals/(#.*)?$")); pg.wait_for_timeout(1500)
        chk(f"{N}: «cancel» goes back to Phsar, at the same offer", pg.locator("article.card").filter(has_text=T).count() == 1); chk(f"{N}: no order button before ordering", pg.locator(".opill").count() == 0)
        pg.goto(f"{S}/deals/order.html?d={did}"); pg.wait_for_selector("#f")
        chk(f"{N}: what was typed is kept", pg.input_value("input[name=phone]") == "012 345 678" and pg.input_value("select[name=area]") == "ចំការមន")
        pg.click(".qty button[data-q='5']"); pg.click("#send"); pg.wait_for_selector(".inv"); t = pg.inner_text("#app"); no = int(pg.inner_text(".ih b").strip("#"))
        chk(f"{N}: invoice number 1–100", 1 <= no <= 100, no); chk(f"{N}: dish × 5, ៛8,000, delivery, total ៛44,000", all(x in t for x in (T + " × ៥", "៛8,000", "៛40,000", "៛4,000", "៛44,000")))
        chk(f"{N}: phone masked, page fits", "012 345" not in t and "678" in t and fits()); shot("2invoice", True)
        url = pg.url; pg.reload(); pg.wait_for_selector(".inv"); chk(f"{N}: same invoice after reload", pg.inner_text(".ih b") == f"#{no}")
        for path, name in (("/deals/", "Phsar"), ("/", "Home")):
            pg.goto(S + path); pg.wait_for_selector(".opill", timeout=15000); chk(f"{N}: {name} shows the waiting order #{no}", f"#{no}" in pg.inner_text(".opill"), pg.inner_text(".opill")); shot("3" + name)
            hit = pg.evaluate("(()=>{const r=document.querySelector('.opill').getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!(e&&e.closest('.opill'))&&r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&r.height<70})()")
            chk(f"{N}: the button on {name} is free to tap", hit); chk(f"{N}: it covers no other round button on {name}", pg.evaluate("(()=>{const a=document.querySelector('.opill').getBoundingClientRect();return ![...document.querySelectorAll('button,a')].some(e=>{if(e.closest('.opill'))return false;const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.position==='fixed'&&r.width&&r.width<90&&c.visibility!=='hidden'&&r.left<a.right&&r.right>a.left&&r.top<a.bottom&&r.bottom>a.top})})()")); chk(f"{N}: no install message over it", pg.locator(".insp").count() == 0)
        oid = next(o["id"] for o in call("/api/orders?status=open", None, ed)["orders"] if o["no"] == no and o["title"] == T)
        pg.goto(S + "/deals/"); pg.wait_for_selector(".opill"); call(f"/api/orders/{oid}", {"action": "seller_ok"}, ed)
        pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_selector(".opill.new", timeout=8000); chk(f"{N}: a change is announced", "រៀបចំ" in pg.inner_text(".opill")); shot("4change")
        pg.click(".opill"); pg.wait_for_selector(".inv"); chk(f"{N}: the button opens the invoice; too late to cancel", pg.inner_text(".ih b") == f"#{no}" and pg.locator("#icx").count() == 0 and pg.locator(".st4 li.on").count() == 2)
        call(f"/api/orders/{oid}", {"action": "delivering"}, ed); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_function("document.querySelectorAll('.st4 li.on').length===3", timeout=8000); chk(f"{N}: open invoice follows by itself", True)
        call(f"/api/orders/{oid}", {"action": "done"}, ed); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_selector(".inv.ok2", timeout=8000); shot("5done", True)
        pg.goto(f"{S}/deals/order.html?d={did}"); pg.wait_for_selector("#f"); pg.fill("input[name=phone]", "12"); pg.click("#send"); pg.wait_for_function("document.querySelector('#err').textContent"); chk(f"{N}: a wrong phone is explained in Khmer", "លេខទូរស័ព្ទ" in pg.inner_text("#err")); pg.fill("input[name=phone]", "012 345 678"); pg.click("#send"); pg.wait_for_selector("#icx"); no2 = pg.inner_text(".ih b")
        pg.click("#icx"); chk(f"{N}: cancel asks for a second tap", "ម្ដងទៀត" in pg.inner_text("#icx")); pg.click("#icx"); pg.wait_for_selector(".inv.x"); chk(f"{N}: cancelled", "អ្នកបានបោះបង់" in pg.inner_text(".is")); shot("6cancelled", True)
        pg.goto(S + "/deals/order.html?mine=1"); pg.wait_for_selector(".mo"); chk(f"{N}: my orders lists both", pg.locator(".mo").count() == 2 and no2 in pg.inner_text("#app") and fits()); shot("7mine")
        pg.goto(S + "/deals/"); pg.wait_for_timeout(2500); chk(f"{N}: nothing waiting → no button", pg.locator(".opill").count() == 0)
        pg.goto(S + "/deals/order.html?k=" + "0" * 24); pg.wait_for_timeout(1200); chk(f"{N}: a wrong key opens nothing", pg.locator(".inv").count() == 0 and "រកមិនឃើញ" in pg.inner_text("#app"))
        if not mob:
            d = ctx.new_page(); d.route("**/*", route); d.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(ed)})"); d.goto(S + "/deals/desk.html"); d.wait_for_timeout(1500); d.click("[data-st=all]"); d.wait_for_timeout(1200)
            c = d.locator("article.o").filter(has_text=T).first.inner_text(); chk("desk: same number, and says the buyer cancelled", no2 in c.translate(str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")) and "អ្នកទិញបោះបង់" in c, c[:70])
        ctx.close()
    chk("no page errors", not errs, errs[:3]); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
