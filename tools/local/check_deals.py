"""21 Dec (Mak): the separate DEALS TEST page (docs/deals/). A seller posts a deal with a photo, the editor approves it in
«រង់ចាំពិនិត្យ», a signed-out buyer sees the card with a Telegram order link (prefilled message), call and map links.
Needs the local post server (see check_reader_paging.py). Run: python3 tools/local/check_deals.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request, urllib.parse, struct, zlib
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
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
seller = sign(880000 + s, "Bong Srey", f"bongsrey{s}"); ed = sign(1001, "Mak", "mak")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token):
        ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(token)})")
        return pg, errs
    # seller posts
    pg, e1 = page(seller); pg.goto("http://localhost:8000/deals/", wait_until="load"); pg.wait_for_timeout(1500)
    pg.click("#post"); pg.wait_for_timeout(400)
    chk("seller: the form opens (signed in, no Telegram button)", pg.is_visible("#fBody") and pg.is_visible("input[name=title]"))
    chk("seller: order username prefilled with their own", pg.input_value("input[name=orders_tg]") == f"bongsrey{s}")
    pg.set_input_files("#file", "/tmp/deal.png"); pg.wait_for_timeout(1500)
    pg.fill("input[name=title]", T); pg.fill("input[name=price]", "៛5,000"); pg.fill("input[name=old_price]", "៛6,000")
    pg.select_option("#area", "ដូនពេញ"); pg.fill("input[name=place]", "ក្បែរផ្សារកណ្តាល"); pg.fill("input[name=hours]", "06:00–23:59")
    pg.fill("input[name=phone]", "012 345 678"); pg.check("#adult"); pg.click("#send"); pg.wait_for_timeout(1800)
    chk("seller: sent — shown in «របស់ខ្ញុំ» as waiting", "រង់ចាំពិនិត្យ" in pg.inner_text("#list"), pg.inner_text("#list")[:120])
    chk("seller: their waiting photo shows", pg.evaluate("()=>{const i=document.querySelector('#list img');return !!i&&i.complete&&i.naturalWidth>0}"))
    # a buyer does not see it yet
    pb, e2 = page(None); pb.goto("http://localhost:8000/deals/", wait_until="load"); pb.wait_for_timeout(1500)
    chk("buyer: not shown before approval", T not in pb.inner_text("#list"))
    # editor approves from #review
    pe, e3 = page(ed); pe.goto("http://localhost:8000/deals/#review", wait_until="load"); pe.wait_for_timeout(1800)
    chk("editor: #review opens «រង់ចាំពិនិត្យ» with the deal", T in pe.inner_text("#list"))
    pe.locator("article.card").filter(has_text=T).locator("[data-act=approve]").click(); pe.wait_for_timeout(1500)
    # buyer sees it, with links
    pb.reload(); pb.wait_for_timeout(1800)
    card = pb.locator("article.card").filter(has_text=T)
    chk("buyer: the approved deal shows", card.count() == 1)
    href = card.locator("a.order").get_attribute("href") if card.count() else ""
    chk("buyer: «កុម្ម៉ង់» opens the seller's Telegram with the order written", href.startswith(f"https://t.me/bongsrey{s}?text=") and "នំបញ្ចុក" in urllib.parse.unquote(href), href[:80])
    chk("buyer: call link", card.locator("a[href^='tel:']").get_attribute("href") == "tel:012345678")
    chk("buyer: map link to Google Maps", "google.com/maps/search" in (card.locator("a[href*='google.com/maps']").get_attribute("href") or ""))
    chk("buyer: photo loads (public now)", card.locator("img").first.evaluate("i=>i.complete&&i.naturalWidth>0"))
    chk("buyer: «បើកឥឡូវ» badge from the hours", "បើកឥឡូវ" in card.inner_text())
    chk("buyer: the Khan shows once", card.inner_text().count("ដូនពេញ") == 1, card.inner_text()[-60:])
    pb.click("[data-area='ចំការមន']"); pb.wait_for_timeout(300)
    chk("buyer: another district hides it", T not in pb.inner_text("#list"))
    chk("page is hidden from Google (noindex)", 'noindex' in (pb.locator("meta[name=robots]").get_attribute("content") or ""))
    chk("no page errors", not (e1 + e2 + e3), (e1 + e2 + e3)[:3])
    pb.set_viewport_size({"width": 360, "height": 800}); pb.click("[data-area='']"); pb.wait_for_timeout(300)
    pb.screenshot(path="/tmp/deals_phone.png", full_page=False)
    chk("no sideways scroll at 360 px", pb.evaluate("document.documentElement.scrollWidth<=360"))
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
