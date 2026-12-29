"""22 Dec (Mak): on a computer the sideways rows must move (‹ › buttons) and every deal photo box is the same size
whatever the photo's shape (tall or wide). Also: the Order Desk map fits the screen. Phones keep swiping, no buttons.
Needs the local post server and Leaflet in /tmp/lf (see check_deals.py). Run: python3 tools/local/check_rows_desktop.py docs"""
import sys, os, threading, http.server, functools, json, hashlib, hmac, time, urllib.request, struct, zlib
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
LF = "/tmp/lf/node_modules/leaflet/dist/"
def req(path, body=None, token=None, ctype="application/json"):
    h = {"Content-Type": ctype}
    if token: h["Authorization"] = "Bearer " + token
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=data, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    tok = req("/api/auth/telegram", d)["token"]; req("/api/me/adult", {"adult": True}, tok); return tok
def png(w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
ed = sign(1001, "Mak"); s = int(time.time()) % 100000
for i, (w, h) in enumerate([(60, 220), (320, 80), (100, 100), (60, 220), (320, 80), (200, 150), (60, 220)]):   # tall, wide, square…
    key = req("/api/upload", png(w, h, (40 * i % 255, 120, 200)), ed, "image/png")["key"]
    req("/api/deals", {"title": f"Shape {w}x{h} {s}-{i}", "price_num": 4000 + i, "currency": "KHR", "area": "ទួលគោក", "place": "ផ្សារទួលគោក",
                       "orders_tg": "mak_test", "media_key": key, "days": 1}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def look(url, w, h=900, phone=False):
        ctx = b.new_context(viewport={"width": w, "height": h}, service_workers="block", is_mobile=phone, has_touch=phone)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/" in u:
                f = u.split("/leaflet/1.9.4/", 1)[1].split("?")[0].replace(".min", "")
                if f.endswith(".png") and not f.startswith("images/"): f = "images/" + f
                return r.fulfill(path=LF + f) if os.path.exists(LF + f) else r.abort()
            if "tile.openstreetmap.org" in u: return r.fulfill(body=png(256, 256, (230, 230, 220)), content_type="image/png")
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        pg.add_init_script(f"localStorage.setItem('kan_session',{json.dumps(ed)})")
        pg.goto(url, wait_until="load"); pg.wait_for_timeout(3500)
        return pg, errs
    # Home strip on a computer
    pc, e1 = look("http://localhost:8000/index.html", 1366)
    hs = pc.eval_on_selector_all("section.dls:not(.oppb) .dlp", "els=>els.map(e=>Math.round(e.getBoundingClientRect().height))")
    chk("Home (computer): every deal photo box the same height (tall and wide photos)", len(hs) >= 5 and len(set(hs)) == 1, hs)
    ch = pc.eval_on_selector_all("section.dls:not(.oppb) .dlc", "els=>els.map(e=>Math.round(e.getBoundingClientRect().height))")
    chk("Home (computer): every deal card the same height", len(set(ch)) == 1, ch)
    r = pc.locator("section.dls:not(.oppb) .rsb.r"); l = pc.locator("section.dls:not(.oppb) .rsb.l")
    chk("Home (computer): › shown, ‹ hidden at the start", r.is_visible() and l.is_disabled())
    x0 = pc.eval_on_selector("section.dls:not(.oppb) .dlrow", "e=>e.scrollLeft"); r.click(); pc.wait_for_timeout(900)
    x1 = pc.eval_on_selector("section.dls:not(.oppb) .dlrow", "e=>e.scrollLeft")
    chk("Home (computer): › moves the deals row right", x1 > x0 + 100, (x0, x1))
    chk("Home (computer): ‹ appears after moving", not l.is_disabled())
    l.click(); pc.wait_for_timeout(900)
    chk("Home (computer): ‹ moves it back", pc.eval_on_selector("section.dls:not(.oppb) .dlrow", "e=>e.scrollLeft") < x1)
    chk("Home (computer): the clicks did not open a deal", pc.url.endswith("/index.html"))
    if pc.locator("section.mtrend").count() and pc.eval_on_selector("section.mtrend .mtrow", "e=>e.scrollWidth>e.clientWidth+4"):
        m0 = pc.eval_on_selector("section.mtrend .mtrow", "e=>e.scrollLeft"); pc.locator("section.mtrend .rsb.r").click(); pc.wait_for_timeout(900)
        chk("Home (computer): › also moves the trending row", pc.eval_on_selector("section.mtrend .mtrow", "e=>e.scrollLeft") > m0)
    elif pc.locator("section.mtrend").count():
        chk("Home (computer): trending row fits, so its › stays hidden", not pc.locator("section.mtrend .rsb.r").is_visible())
    pc.locator("section.dls:not(.oppb)").screenshot(path="/tmp/strip_desktop.png")
    # phone: no buttons, same photo sizes
    pp, e2 = look("http://localhost:8000/index.html", 412, 915, True)
    chk("Home (phone): no ‹ › buttons (swipe)", not pp.locator("section.dls:not(.oppb) .rsb.r").is_visible())
    hs = pp.eval_on_selector_all("section.dls:not(.oppb) .dlp", "els=>els.map(e=>Math.round(e.getBoundingClientRect().height))")
    chk("Home (phone): photo boxes the same height", len(set(hs)) == 1, hs)
    # deals page
    pd, e3 = look("http://localhost:8000/deals/", 1366)
    hs = pd.eval_on_selector_all("article.card .ph", "els=>els.map(e=>Math.round(e.getBoundingClientRect().height))")
    chk("deals page: every photo box the same height", len(hs) >= 5 and len(set(hs)) == 1, sorted(set(hs)))
    c0 = pd.eval_on_selector("#chips", "e=>e.scrollLeft"); pd.locator(".chw .rsb.r").click(); pd.wait_for_timeout(900)
    chk("deals page (computer): › moves the Khan chips", pd.eval_on_selector("#chips", "e=>e.scrollLeft") > c0)
    pd.screenshot(path="/tmp/deals_desktop.png")
    # the desk map fits the window
    for w, h in [(1366, 768), (1920, 1600), (412, 915)]:
        pk, e4 = look("http://localhost:8000/deals/desk.html", w, h, w < 500)
        mh = pk.eval_on_selector("#map", "e=>e.getBoundingClientRect().height")
        chk(f"desk {w}x{h}: map fits the screen (≤ window, ≤ 560 px)", mh <= min(h - 100, 560) and mh >= 250, round(mh))
        if w == 1920: pk.screenshot(path="/tmp/desk_tall.png")
    errs = e1 + e2 + e3 + e4
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
