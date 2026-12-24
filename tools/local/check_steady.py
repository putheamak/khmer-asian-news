"""24 Dec 22:41 (Mak's video: "the top video was shaken"): Home → Phsar and reloads, watched frame by frame as the editor sees them (cards get
more lines when the fresh list comes). The picture never goes away once it is there, the header and the card never change place.
No server needed.   Run: python3 tools/local/check_steady.py docs [picture folder]"""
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
def deal(i, **k): return {"id": i, "kind": "street", "title": f"ទំនិញ {i}", "price": "៛2,000", "price_num": 2000, "currency": "KHR", "area": "ទួលគោក", "place": "ផ្លូវ 138", "hours": "00:00-23:59", "photo": f"/m/{i}.jpg", "media_type": "image",
    "created": now - 9000, "checked": now - 9000, "expires": now + 9e5, "status": "live", "seller": {"id": 5, "name": "Oudom"}, "shop": None, "can_order": True, "min_qty": 1, "max_qty": 10, "agreed": True, **k}
PUB = [deal(4, title="បង្អែម", shop_name="ពេញចិត្តលក់បង្អែម", link_owner="other", link_by="The Food Yummy", link="https://www.facebook.com/reel/1/", photo=None, media_type=None)] + [deal(9 - i) for i in range(4)]
ED = [{**d, "taps": {"map": 3, "order": 1, "post": 2}, "edited": now - 500, "edited_by": "Oudom", "phone": "012"} for d in PUB]
ME = {"id": 1, "name": "Mak", "adult": True, "setup": True, "phone": True, "editor": True}
WATCH = """window.J=[];document.addEventListener('DOMContentLoaded',()=>{const t0=performance.now(),f=()=>{const h=document.querySelector('header'),c=document.getElementById('d4'),p=c&&c.querySelector('.ph img'),v=document.querySelector('.dlc[href="/deals/#d4"] .dlp'),s=document.querySelector('.dls');
 J.push({t:Math.round(performance.now()-t0),head:h&&Math.round(h.offsetHeight),card:c?Math.round(c.getBoundingClientRect().top):null,cardH:c?Math.round(c.offsetHeight):null,pic:c?!!(p&&p.complete&&p.naturalWidth):null,home:v?!!(v.querySelector('img')&&v.querySelector('img').complete&&v.querySelector('img').naturalWidth):null});if(performance.now()-t0<6000)requestAnimationFrame(f)};requestAnimationFrame(f)})"""
def lost(J, k):   # how many times the picture was there and went away
    s = [a[k] for a in J if a[k] is not None]; return sum(1 for a, b in zip(s, s[1:]) if a and not b), s.count(False)
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    for w, h in ((390, 844), (1500, 900)):
        c = b.new_context(viewport={"width": w, "height": h}, service_workers="block"); st = {"n": 0}
        def route(r):
            u = r.request.url
            if r.request.method == "OPTIONS": return r.fulfill(status=204, headers=H)
            if "/api/deals" in u:
                time.sleep(.6); e = bool(r.request.headers.get("authorization")); return r.fulfill(json={"deals": ED if e else PUB, "areas": ["ទួលគោក"], "editor": e, "waiting": 0, "bot": "x_bot", "min_order": {"KHR": 0, "USD": 0}}, headers=H)
            if "/api/me" in u: time.sleep(.9); return r.fulfill(json={"user": ME, "posts": [], "pages": []}, headers=H)
            if "/api/feed" in u: return r.fulfill(json={"posts": [], "more": False}, headers=H)
            if "/api/fb" in u: st["n"] += 1; time.sleep(.3); return r.fulfill(json={"thumb": f"https://pic.example/m/t{st['n']}.svg", "w": 720, "h": 1280}, headers=H)
            if "/m/bad" in u: return r.fulfill(status=403, headers=H)
            if "/m/" in u: time.sleep(.15); return r.fulfill(body=PIC, content_type="image/svg+xml", headers={**H, "Cache-Control": "max-age=9999"})
            return r.continue_() if u.startswith(O) else r.abort()
        c.route("**/*", route); c.add_init_script("try{localStorage.setItem('kan_session','x')}catch(e){}"); c.add_init_script(WATCH)
        g = c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        g.goto(O + "/"); g.wait_for_selector(".dlc", timeout=15000); g.wait_for_timeout(2500)
        g.goto(O + "/deals/"); g.wait_for_selector("#d4"); g.wait_for_timeout(2500)
        for name, path in (("Home → Phsar", "/deals/"), ("Phsar again", "/deals/")):
            g.goto(O + "/"); g.wait_for_timeout(3500); J = g.evaluate("J"); L, B = lost(J, "home"); chk(f"{w}: Home: the offer's photo never goes away", L == 0 and any(a["home"] for a in J), {"gone": L, "blank frames": B})
            g.goto(O + path); g.wait_for_selector("#d4"); g.wait_for_timeout(3000); J = g.evaluate("J"); L, B = lost(J, "pic"); chk(f"{w}: {name}: the top photo never goes away", L == 0 and any(a["pic"] for a in J), {"gone": L, "blank frames": B})
            hs = sorted({a["head"] for a in J if a["head"]}); ts = sorted({a["card"] for a in J if a["card"] is not None}); ch = sorted({a["cardH"] for a in J if a["cardH"]})
            chk(f"{w}: {name}: header, card and card's length stay still", hs[-1] - hs[0] <= 2 and ts[-1] - ts[0] <= 2 and ch[-1] - ch[0] <= 2, [hs, ts, ch])
        g.evaluate("window.K=document.querySelector('#d4 .ph img');DEALS=DEALS.map(d=>({...d,price:'៛9,999'}));draw()"); chk(f"{w}: a changed price is drawn, the photo is the very same one", g.evaluate("K.isConnected&&K===document.querySelector('#d4 .ph img')") and "9,999" in g.inner_text("#d4"))
        g.evaluate("LinkPost.info(DEALS[0].link,API)"); g.click("#d4 .lkp"); g.wait_for_selector("#d4 .ph.play iframe"); g.evaluate("window.K=document.querySelector('#d4 iframe');DEALS=DEALS.map(d=>({...d,price:'៛8,888'}));draw()"); chk(f"{w}: a playing video is not stopped by a redraw", g.evaluate("K.isConnected") and "8,888" in g.inner_text("#d4"))
        # a remembered picture that is no longer served
        g.evaluate("(()=>{for(const k of ['kan_dlk','kan_fbi']){const m=JSON.parse(localStorage.getItem(k)||'{}');for(const l in m)m[l].thumb='https://pic.example/m/bad.svg';localStorage.setItem(k,JSON.stringify(m))}})()")
        g.goto(O + "/deals/"); g.wait_for_timeout(3000); chk(f"{w}: an outdated photo is replaced by a new one", g.evaluate("(()=>{const i=document.querySelector('#d4 .ph img');return !!(i&&i.naturalWidth&&!/bad/.test(i.src))})()"))
        if SHOTS: g.screenshot(path=f"{SHOTS}/steady{w}.png")
        g.goto(O + "/"); g.wait_for_timeout(3500); chk(f"{w}: the same on Home", g.evaluate("(()=>{const i=document.querySelector('.dlc[href=\"/deals/#d4\"] img');return !!(i&&i.naturalWidth&&!/bad/.test(i.src))})()"))
        chk(f"{w}: no page errors", not errs, errs[:3]); c.close()
    b.close()
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
