"""22 Dec (Mak): seller pages on the deals test. A member who runs a Page posts a deal AS the Page («ផុសជា»); the card shows
the Page's name; tapping it opens the shop (#shop=p<id>): name, about, «បើកទំព័រក្នុង តាព្រហ្ម», only that shop's deals,
← back to all. A seller without a Page gets a shop too (#shop=s<user id>) and a tip about Pages in the form.
Needs the local post server. Run: python3 tools/local/check_shop.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request, struct, zlib
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def req(path, body=None, token=None, ctype="application/json"):
    h = {"Content-Type": ctype}
    if token: h["Authorization"] = "Bearer " + token
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=data, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name, user):
    d = {"id": str(tg), "first_name": name, "username": user, "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    tok = req("/api/auth/telegram", d)["token"]; req("/api/me/adult", {"adult": True}, tok); return tok
def png(w=64, h=48):
    raw = b"".join(b"\x00" + bytes([90, 160, 210]) * w for _ in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
open("/tmp/deal.png", "wb").write(png())
s = int(time.time()) % 100000
owner = sign(860000 + s, "Srey Pov", f"sreypov{s}"); plain = sign(861000 + s, "Dara", f"dara{s}"); ed = sign(1001, "Mak", "mak")
pg = req("/api/me/pages", {"name_km": f"ហាងនំស្រីពៅ {s}", "name_en": "Srey Pov Cakes", "handle": f"@sreypovcakes{s}", "kind": "business",
                           "site": "https://www.facebook.com/sreypovcakes", "about": "នំខេកធ្វើដោយដៃ នៅទួលគោក"}, owner)["page"]
req(f"/api/mod/pages/{pg['id']}", {"action": "approve"}, ed)
SLUG = pg["slug"]; T1 = f"នំខេកខួបកំណើត {s}"; T2 = f"នំបញ្ចុក ដារ៉ា {s}"
k = req("/api/upload", png(), plain, "image/png")["key"]
d2 = req("/api/deals", {"title": T2, "price_num": 5000, "currency": "KHR", "area": "ដូនពេញ", "place": "ផ្សារកណ្តាល", "orders_tg": f"dara{s}", "media_key": k}, plain)["deal"]
req(f"/api/deals/{d2['id']}", {"action": "approve"}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412):
        ctx = b.new_context(viewport={"width": w, "height": 915}, is_mobile=w < 500, has_touch=w < 500); pgx = ctx.new_page(); errs = []
        pgx.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pgx.route("**/*", route)
        if token: pgx.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(token)})")
        return pgx, errs
    # the Page owner posts as the Page
    po, e1 = page(owner); po.goto("http://localhost:8000/deals/", wait_until="load"); po.wait_for_timeout(1500)
    po.click("#post"); po.wait_for_timeout(1200)
    opts = po.eval_on_selector_all("#asSel option", "o=>o.map(x=>x.value)")
    chk("owner: «ផុសជា» offers myself and my Page", po.is_visible("#asSel") and opts == ["", SLUG], opts)
    chk("owner: no Page tip (they have one)", not po.is_visible("#asTip"))
    po.select_option("#asSel", SLUG)
    po.set_input_files("#file", "/tmp/deal.png"); po.wait_for_timeout(1500)
    po.fill("input[name=title]", T1); po.fill("input[name=price_num]", "20000")
    po.select_option("#area", "ទួលគោក"); po.fill("input[name=place]", "ផ្សារទួលគោក"); po.fill("input[name=phone]", "012 111 222")
    po.click("#send"); po.wait_for_timeout(1800)
    chk("owner: sent, waiting under the Page's name", T1 in po.inner_text("#list") and f"ហាងនំស្រីពៅ {s}" in po.inner_text("#list"))
    d1 = [d for d in req("/api/deals?which=review", token=ed)["deals"] if d["title"] == T1][0]
    req(f"/api/deals/{d1['id']}", {"action": "approve"}, ed)
    # a member without a Page sees the tip
    pp, e2 = page(plain); pp.goto("http://localhost:8000/deals/", wait_until="load"); pp.wait_for_timeout(1500)
    pp.click("#post"); pp.wait_for_timeout(1200)
    chk("member without a Page: no «ផុសជា», a tip about Pages instead", not pp.is_visible("#asSel") and pp.is_visible("#asTip"))
    # a buyer opens the shop from the card
    pb, e3 = page(None); pb.goto("http://localhost:8000/deals/", wait_until="load"); pb.wait_for_timeout(1800)
    card = pb.locator("article.card").filter(has_text=T1)
    chk("buyer: the card shows the Page's name with «ទំព័រ»", f"ហាងនំស្រីពៅ {s}" in card.inner_text() and "ទំព័រ" in card.locator(".who").inner_text())
    card.locator("a.who").click(); pb.wait_for_timeout(1500)
    lst = pb.inner_text("#list")
    chk("shop: opens at #shop=" + SLUG, pb.url.endswith("#shop=" + SLUG), pb.url)
    chk("shop: name, about and the Page link", f"ហាងនំស្រីពៅ {s}" in lst and "នំខេកធ្វើដោយដៃ" in lst and pb.locator(f".shop a[href='/s/{SLUG}']").count() == 1)
    chk("shop: only this shop's deals", T1 in lst and T2 not in lst and pb.locator("article.card").count() == 1)
    chk("shop: Khan chips and tabs hidden", not pb.is_visible("#chips") and not pb.is_visible("#tabs"))
    chk("shop: «កុម្ម៉ង់» still there", pb.locator("article.card a.order").count() == 1)
    pb.screenshot(path="/tmp/shop.png", full_page=True)
    chk("shop: no sideways scroll at 412 px", pb.evaluate("document.documentElement.scrollWidth<=412"))
    pb.click("a.back"); pb.wait_for_timeout(1500)
    chk("← back: all deals again", T1 in pb.inner_text("#list") and T2 in pb.inner_text("#list") and pb.is_visible("#chips"))
    pb.go_back(); pb.wait_for_timeout(1500)
    chk("phone Back returns to the shop", "#shop=" + SLUG in pb.url and pb.locator(".shop").count() == 1)
    # a seller without a Page has a shop too
    pb.goto(f"http://localhost:8000/deals/#shop=s{d2['seller']['id']}", wait_until="load"); pb.wait_for_timeout(1800)
    lst = pb.inner_text("#list")
    chk("seller shop (#shop=s…): their name and only their deals", "Dara" in lst and T2 in lst and T1 not in lst and pb.locator(".shop a[href^='/s/']").count() == 0)
    pb.goto("http://localhost:8000/deals/#shop=p999999999", wait_until="load"); pb.wait_for_timeout(1800)
    chk("unknown shop: back to all deals", pb.locator(".shop").count() == 0 and T1 in pb.inner_text("#list"))
    errs = e1 + e2 + e3
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
