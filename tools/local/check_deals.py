"""21–22 Dec (Mak): the separate DEALS TEST pages (docs/deals/). A seller posts a deal (own photo, optional link, exact place
by LAT, LON, price as a number, 1–30 days); the editor approves it in «រង់ចាំពិនិត្យ»; a signed-out buyer opens «កុម្ម៉ង់»
→ order.html (phone, name, Khan, address and/or location, «ចំនួន» 1–10, COD total = price × qty + delivery); the order
lands on the editor's Order Desk (desk.html: map pins, actions).
Needs the local post server (see check_reader_paging.py) and Leaflet from npm in /tmp/lf (the sandbox cannot reach cdnjs):
  mkdir -p /tmp/lf && cd /tmp/lf && npm i leaflet@1.9.4
Run: python3 tools/local/check_deals.py docs"""
import sys, os, threading, http.server, functools, json, hashlib, hmac, time, urllib.request, struct, zlib
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
LF = "/tmp/lf/node_modules/leaflet/dist/"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name, user):
    d = {"id": str(tg), "first_name": name, "username": user, "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
def png(w=64, h=48):   # a small real PNG for the file picker
    raw = b"".join(b"\x00" + bytes([200, 120, 40]) * w for _ in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
open("/tmp/deal.png", "wb").write(png())
s = int(time.time()) % 100000
T = f"នំបញ្ចុកសម្លខ្មែរ {s}"   # unique per run (the local database keeps earlier runs)
seller = sign(880000 + s, "Bong Srey", f"bongsrey{s}"); ed = sign(1001, "Mak", "mak"); call("/api/deals/settings", {"min_khr": 15000}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
TILE = png(256, 256)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, geo=None):
        ctx = b.new_context(viewport={"width": w, "height": 915}, is_mobile=True, has_touch=True,
                            geolocation=geo, permissions=["geolocation"] if geo else [])
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/" in u:
                f = u.split("/leaflet/1.9.4/", 1)[1].split("?")[0].replace(".min", "")
                if f.endswith(".png") and not f.startswith("images/"): f = "images/" + f
                return r.fulfill(path=LF + f) if os.path.exists(LF + f) else r.abort()
            if "tile.openstreetmap.org" in u: return r.fulfill(body=TILE, content_type="image/png")
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(token)})")
        return pg, errs
    # ---- seller posts: photo, link, LAT/LON, $ price, 14 days
    pg, e1 = page(seller); pg.goto("http://localhost:8000/deals/", wait_until="load"); pg.wait_for_timeout(1500)
    pg.click("#post"); pg.wait_for_timeout(400)
    chk("seller: the form opens (signed in)", pg.is_visible("#fBody") and pg.is_visible("input[name=title]"))
    chk("seller: order username prefilled with their own", pg.input_value("input[name=orders_tg]") == f"bongsrey{s}")
    chk("seller: photo AND video accepted", "video/" in (pg.get_attribute("#file", "accept") or "") and "image/" in (pg.get_attribute("#file", "accept") or ""))
    chk("seller: «រយៈពេល» offers 1–30 days", pg.locator("#days option").count() == 30)
    pg.set_input_files("#file", "/tmp/deal.png"); pg.wait_for_timeout(1500)
    pg.fill("input[name=title]", T); pg.fill("input[name=price_num]", "5000"); pg.fill("input[name=old_price_num]", "6000")
    pg.fill("input[name=link]", "https://www.tiktok.com/@bongsrey/video/1234567")
    pg.select_option("#area", "ដូនពេញ"); pg.fill("input[name=place]", "ក្បែរផ្សារកណ្តាល"); pg.fill("input[name=hours]", "06:00–23:59")
    pg.fill("#latlon", "11.569400, 104.921000"); pg.dispatch_event("#latlon", "change"); pg.wait_for_timeout(500)
    chk("seller: typed LAT, LON shows a map pin", pg.is_visible("#minimap") and pg.locator("#minimap .leaflet-marker-icon").count() == 1)
    pg.select_option("#days", "14")
    pg.fill("input[name=phone]", "012 345 678"); pg.check("#adult"); pg.click("#send"); pg.wait_for_timeout(1800)
    chk("seller: sent — shown in «របស់ខ្ញុំ» as waiting", "រង់ចាំពិនិត្យ" in pg.inner_text("#list"), pg.inner_text("#list")[:120])
    # ---- editor approves from #review
    pe, e3 = page(ed); pe.goto("http://localhost:8000/deals/#review", wait_until="load"); pe.wait_for_timeout(1800)
    chk("editor: #review opens «រង់ចាំពិនិត្យ» with the deal", T in pe.inner_text("#list"))
    chk("editor: a link to the Order Desk", pe.locator("a[href='desk.html']").count() == 1)
    pe.locator("article.card").filter(has_text=T).locator("[data-act=approve]").click(); pe.wait_for_timeout(1500)
    # ---- buyer sees the card
    pb, e2 = page(None, geo={"latitude": 11.5512, "longitude": 104.9301})
    pb.goto("http://localhost:8000/deals/", wait_until="load"); pb.wait_for_timeout(1800)
    card = pb.locator("article.card").filter(has_text=T)
    chk("buyer: the approved deal shows", card.count() == 1)
    chk("buyer: price formatted from the number", "៛5,000" in card.inner_text() and "៛6,000" in card.inner_text())
    chk("buyer: «មើលលើ TikTok» link", card.locator(".cred a[target=_blank]").get_attribute("href") == "https://www.tiktok.com/@bongsrey/video/1234567" and "TikTok" in card.locator(".cred a[target=_blank]").inner_text())
    chk("buyer: map goes to the exact LAT, LON", "query=11.5694,104.921" in (card.locator("a[href*='google.com/maps']").get_attribute("href") or ""))
    href = card.locator("a[data-tap=order]").get_attribute("href") if card.count() else ""
    chk("buyer: «កុម្ម៉ង់» opens the order form", href.startswith("order.html?d="), href)
    chk("buyer: the Khan shows once", card.inner_text().count("ដូនពេញ") == 1)
    pb.set_viewport_size({"width": 360, "height": 800}); pb.wait_for_timeout(200)
    chk("deals: no sideways scroll at 360 px", pb.evaluate("document.documentElement.scrollWidth<=360"))
    pb.screenshot(path="/tmp/deals_phone.png")
    # ---- buyer orders
    card.locator("a[data-tap=order]").click(); pb.wait_for_load_state("load"); pb.wait_for_timeout(1500)
    chk("order: form shows the deal", T in pb.inner_text("#app"))
    chk("order: «ចំនួន» 3–10 (24 Dec: delivery from ៛15,000)", pb.locator(".qty button").count() == 8 and pb.locator(".qty button").first.inner_text() == "៣")
    chk("order: starts at 3 = ៛19,000", "៛19,000" in pb.inner_text("#sum"), pb.inner_text("#sum"))
    pb.click(".qty button[data-q='3']"); pb.wait_for_timeout(150)
    chk("order: total for 3 = 5,000 × 3 + 4,000 = ៛19,000", "៛19,000" in pb.inner_text("#sum") and pb.input_value("#cod") == "19,000")
    chk("order: COD box is read-only", pb.get_attribute("#cod", "readonly") is not None)
    pb.fill("input[name=phone]", "012 999 888"); pb.select_option("select[name=area]", "ចំការមន")
    pb.click("#send"); pb.wait_for_timeout(500)
    chk("order: asks for an address or location", "អាសយដ្ឋាន" in pb.inner_text("#err"))
    pb.click("#myloc"); pb.wait_for_timeout(800)
    chk("order: «ប្រើទីតាំងរបស់ខ្ញុំ» fills LAT, LON and pins the map", pb.input_value("#latlon").startswith("11.5512") and pb.locator("#minimap .leaflet-marker-icon").count() == 1, pb.input_value("#latlon"))
    pb.screenshot(path="/tmp/order_phone.png", full_page=True)
    chk("order: no sideways scroll at 360 px", pb.evaluate("document.documentElement.scrollWidth<=360"))
    pb.fill("input[name=name]", "ស្រីចិត្ត"); pb.click("#send"); pb.wait_for_timeout(1500)
    txt = pb.inner_text("#app")
    chk("order: success with the order number and ៛19,000", "បានកុម្ម៉ង់ហើយ" in txt and "#" in txt and "៛19,000" in txt, txt[:120])
    # ---- the desk
    pd, e4 = page(ed, w=1280); pd.goto("http://localhost:8000/deals/desk.html", wait_until="load"); pd.wait_for_timeout(1800)
    o = pd.locator("article.o").filter(has_text=T).first
    chk("desk: the new order is listed", o.count() == 1 and "ស្រីចិត្ត" in o.inner_text() and "៛19,000" in o.inner_text())
    chk("desk: buyer phone is a call link", o.locator("a[href='tel:012999888']").count() == 1)
    chk("desk: the order has a pin on the map", pd.locator("#map path.leaflet-interactive").count() >= 1)
    chk("desk: says the bot is not connected yet", "ORDER_BOT_TOKEN" in pd.inner_text("#bar"))
    for a, word in [("accept", "បានទទួល"), ("send", "ផ្ញើទៅអ្នកលក់"), ("seller_ok", "អ្នកលក់យល់ព្រម"), ("delivering", "កំពុងដឹក")]:
        o.locator(f"[data-a={a}]").click(); pd.wait_for_timeout(900); o = pd.locator("article.o").filter(has_text=T).first
        chk(f"desk: «{a}» → {word}", word in o.inner_text(), o.inner_text()[:60])
    o.locator("[data-a=cancel]").click(); pd.wait_for_timeout(200)
    chk("desk: cancel asks for a second tap", "ចុចម្ដងទៀត" in o.inner_text())
    o.locator("[data-a=done]").click(); pd.wait_for_timeout(900)
    chk("desk: done → off the open list", pd.locator("article.o").filter(has_text=T).count() == 0)
    pd.screenshot(path="/tmp/desk.png")
    ps, e5 = page(seller, w=1280); ps.goto("http://localhost:8000/deals/desk.html", wait_until="load"); ps.wait_for_timeout(1200)
    chk("desk: a non-editor sees no orders", ps.locator("article.o").count() == 0 and "អ្នកកែសម្រួល" in ps.inner_text("#bar"))
    errs = e1 + e2 + e3 + e4 + e5
    chk("no page errors", not errs, errs[:3])
    chk("pages hidden from Google (noindex)", all('noindex' in open(os.path.join(DOCS, "deals", f)).read() for f in ("index.html", "order.html", "desk.html")))
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
