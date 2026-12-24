"""24 Dec 23:50 (Mak): Moderation → «សំណើផ្សារថ្មី». A member's offer waits there (and in Phsar's own tab), the menu shows how many wait, the editor
approves or declines with a reason, the seller finds it in the bell; buyers' orders are not there. Phone and computer.
Needs the local post server (see check_deals.py).   Run: python3 tools/local/check_mod_deals.py docs [picture folder]"""
import sys, os, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; PIC = sys.argv[2] if len(sys.argv) > 2 else None; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"; S = "http://localhost:8000"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name, user):
    d = {"id": str(tg), "first_name": name, "username": user, "auth_date": str(int(time.time()))}
    c = "\n".join(f"{k}={d[k]}" for k in sorted(d)); d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), c.encode(), hashlib.sha256).hexdigest()
    k = call("/api/auth/telegram", d)["token"]; call("/api/me/adult", {"adult": True}, k); return k
s = int(time.time()) % 100000; ed = sign(1001, "Mak", "mak")
for d in call("/api/mod/deals", None, ed)["deals"]: call(f"/api/deals/{d['id']}", {"action": "reject"}, ed)      # start clean
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(n, ok, x=""): print(("PASS " if ok else "FAIL ") + n, x); ok or fails.append(n)
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="640"><rect width="480" height="640" fill="#a63"/></svg>'
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {})); errs = []
    def route(r):
        u = r.request.url
        if "oembed" in u: return r.fulfill(json={"thumbnail_url": "https://pic.example/t.svg"}, headers={"Access-Control-Allow-Origin": "*"})
        if "pic.example" in u: return r.fulfill(body=SVG, content_type="image/svg+xml")
        if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
        return r.continue_() if u.startswith(S) else r.abort()
    def page(tok, w, h):
        c = b.new_context(viewport={"width": w, "height": h}, service_workers="block"); g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e)[:200])); g.route("**/*", route)
        g.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(tok)});sessionStorage.setItem('kan_inst_x','1')}}catch(e){{}}"); return g
    for i, (w, h) in enumerate(((390, 844), (768, 1024), (1440, 900))):
        sk = sign(840000 + s * 3 + i, "Bong Srey", f"srey{s}{i}"); T1, T2 = f"បង្អែម {s}{i}A", f"នំខេក {s}{i}B"
        mk = lambda t: call("/api/deals", {"title": t, "price_num": 8000, "currency": "KHR", "area": "ទួលគោក", "place": "ផ្លូវ 315", "orders_tg": "sweet_shop", "phone": "012 345 678", "days": 3, "link": "https://www.tiktok.com/@shop/video/777", "link_owner": "own"}, sk)["deal"]["id"]
        d1, d2 = mk(T1), mk(T2); tot = call("/api/mod/counts", None, ed)["total"]
        g = page(ed, w, h); g.goto(S + "/"); g.wait_for_timeout(5000); vis = "[...document.querySelectorAll('.mcnt')].filter(x=>x.offsetParent).map(x=>x.textContent)"
        chk(f"{w}: the menu shows how many wait", g.evaluate(vis) == [str(tot)], [g.evaluate(vis), tot])
        if PIC: g.screenshot(path=f"{PIC}/menu{w}.png")
        if g.locator(".navin [data-view=mod]").is_visible() if g.locator(".navin [data-view=mod]").count() else False: g.locator(".navin [data-view=mod]").click()
        else: g.click("[data-a=bmore]"); g.locator("#bmore [data-view=mod]").click()
        g.wait_for_timeout(1500); chk(f"{w}: the tab with its number", "សំណើផ្សារថ្មី (2)" in g.locator("[data-mtab=deals]").inner_text(), g.locator("[data-mtab=deals]").inner_text())
        g.locator("[data-mtab=deals]").click(); g.wait_for_timeout(2000); A = g.locator(f'[data-md="{d1}"]'); t = A.inner_text()
        chk(f"{w}: price, place, phone, seller, first-offer mark", all(x in t for x in (T1, "8,000", "ផ្លូវ 315", "012 345 678", "Bong Srey", "អ្នកលក់ថ្មី")), t[:80])
        chk(f"{w}: the linked post's picture shows", A.locator(".mdm img").count() == 1); chk(f"{w}: no sideways scroll", g.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0)
        chk(f"{w}: buttons are big enough", all(x.bounding_box()["height"] >= 44 for x in A.locator(".pacts button").all()))
        z = g.evaluate("i=>{const c=document.querySelector(`[data-md='${i}']`),m=c.querySelector('.mdm').getBoundingClientRect(),t=c.querySelector('.mdb').getBoundingClientRect(),k=c.querySelector('[data-act=approve]');k.scrollIntoView({block:'center'});const r=k.getBoundingClientRect(),free=[.1,.5,.95].every(x=>k.contains(document.elementFromPoint(r.left+r.width*x,r.top+r.height/2)));const n=[...document.querySelectorAll('.mcnt')].filter(x=>x.offsetParent).every(x=>x.getBoundingClientRect().right<=innerWidth);scrollTo(0,0);return {pic:Math.round(m.width),beside:t.left>=m.right,free,n}}", d1)
        chk(f"{w}: photo beside the words on a wide screen, nothing over Approve, number whole", (z["beside"] and z["pic"] <= 210 if w > 560 else not z["beside"]) and z["free"] and z["n"], z)
        if PIC: g.screenshot(path=f"{PIC}/deals{w}.png")
        g.fill(f"#mdW{d2}", "រូបភាពមិនច្បាស់"); A.locator("[data-act=approve]").click(); g.wait_for_timeout(1800)
        chk(f"{w}: approved → on Phsar, off the list", any(x["id"] == d1 for x in call("/api/deals")["deals"]) and g.locator(f'[data-md="{d1}"]').count() == 0); chk(f"{w}: the other reason being written is kept", g.input_value(f"#mdW{d2}") == "រូបភាពមិនច្បាស់")
        q = page(ed, 1200, 900); q.goto(S + "/deals/#review"); q.wait_for_timeout(2000); chk(f"{w}: Phsar's own waiting tab shows the same", T2 in q.inner_text("#list") and T1 not in q.inner_text("#list")); q.context.close()
        g.locator(f'[data-md="{d2}"] [data-act=reject]').click(); g.wait_for_timeout(1800); n = call("/api/mod/counts", None, ed); chk(f"{w}: declined → empty list, the numbers go down", n["deals"] == 0 and "មិនមានសំណើរង់ចាំ" in g.inner_text("#col") and g.evaluate(vis) == ([str(n["total"])] if n["total"] else []), [n, g.evaluate(vis)])
        m = page(sk, w, h); m.goto(S + "/"); m.wait_for_timeout(3500); chk(f"{w}: a member sees no number", m.locator(".mcnt:visible").count() == 0); m.locator("[data-a=bell]:visible").first.click(); m.wait_for_timeout(1500); x = m.inner_text("#col")
        chk(f"{w}: the seller reads both decisions in the bell", "បានអនុម័តការផ្តល់ជូន" in x and "រូបភាពមិនច្បាស់" in x and T2 in x, x[-160:])
        if PIC: m.screenshot(path=f"{PIC}/bell{w}.png")
        m.context.close(); d3 = mk(f"ស៊ុប {s}{i}"); g.goto("about:blank"); g.goto(S + "/#mod-deals"); g.wait_for_timeout(5000)
        chk(f"{w}: the Telegram alert's link opens the tab", g.locator(f'[data-md="{d3}"]').count() == 1 and "អ្នកលក់ថ្មី" not in g.locator(f'[data-md="{d3}"]').inner_text()); call(f"/api/deals/{d3}", {"action": "reject"}, ed)
        g.locator(f'[data-md="{d3}"] [data-act=approve]').click(); g.wait_for_timeout(1800); chk(f"{w}: decided elsewhere meanwhile → says so, not shown", g.locator(f'[data-md="{d3}"]').count() == 0 and not any(z["id"] == d3 for z in call("/api/deals")["deals"]))
        call(f"/api/deals/{d1}", {"action": "remove"}, ed); g.context.close()
    chk("no page errors", not errs, errs[:3]); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(1 if fails else 0)
