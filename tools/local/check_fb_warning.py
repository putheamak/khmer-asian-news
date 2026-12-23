"""23 Dec 22:40 (Mak): the post window warns when Facebook refuses a video. Run: python3 tools/local/check_fb_warning.py docs [picture folder]"""
import functools, http.server, json, os, sys, threading, time
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOTS = sys.argv[2] if len(sys.argv) > 2 else None; O = "http://127.0.0.1:8000"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(n, ok, x=""): print(("PASS " if ok else "FAIL ") + n, x); ok or fails.append(n)
H = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
NO, OK, SHARE, POST = "https://www.facebook.com/reel/1654", "https://www.facebook.com/reel/777", "https://www.facebook.com/share/r/abc/", "https://www.facebook.com/x/posts/pfbid1"
V = "https://www.facebook.com/share/v/xyz/"
ME = {"id": 1, "name": "Mak", "adult": True, "setup": True, "phone": True}
FEED = [{"id": i, "created": int(time.time()) - i, "text": "", "link": l, "platform": "facebook", "kind": "phos", "status": "public", "user": u} for i, l, u in ((31, NO, ME), (32, NO + "4", {"id": 2, "name": "Other"}))]
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    for w, lang in ((390, "km"), (1300, "en")):
        c = b.new_context(viewport={"width": w, "height": 844}, service_workers="block"); st = {"asked": [], "sent": [], "down": False}
        def route(r):
            u = r.request.url
            if r.request.method == "OPTIONS": return r.fulfill(status=204, headers=H)
            if u.startswith(O): return r.continue_()
            if "/api/fb" in u:
                if "fresh=1" in u: st["asked"].append(u)
                if st["down"]: return r.abort()
                if "share%2Fv" in u:   # not opened at the first try, refused at the second
                    st["v"] = st.get("v", 0) + 1; return r.fulfill(json={"code": 0 if st["v"] % 2 else 400, "thumb": None}, headers=H)
                bad = "1654" in u or "abc" in u
                return r.fulfill(json={"code": 400 if bad else 200, "thumb": None if bad else "https://x.fbcdn.net/a.jpg"}, headers=H)
            if "/api/posts" in u and r.request.method == "POST":
                d = json.loads(r.request.post_data); st["sent"].append(d["link"]); return r.fulfill(json={"post": {"id": 50 + len(st["sent"]), "status": "public", "text": d["text"], "link": d["link"], "created": int(time.time()), "user": ME}}, headers=H)
            if "/api/me" in u: return r.fulfill(json={"user": ME, "posts": []}, headers=H)
            if "fix-link" in u: return r.fulfill(json={"post": {"link": V}}, headers=H)
            if "/api/feed" in u: return r.fulfill(json={"posts": FEED, "more": False}, headers=H)
            return r.abort()
        c.route("**/*", route); c.add_init_script("try{localStorage.setItem('kan_session','x')}catch(e){}")
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.goto(f"{O}/?lang={lang}"); pg.wait_for_timeout(1500)
        def window(): pg.locator("[data-a=newpost]:visible").first.click(); pg.locator("[data-a=showlink]").click()
        G = "id=>{const e=document.querySelector('#ec-'+id+' .nov');return e?e.textContent.trim():''}"; own, other = pg.evaluate(G, 31), pg.evaluate(G, 32)
        chk(f"{w}: in the feed the author reads the full sentence, a reader's view of others is short", own.startswith("⚠️") and other and not other.startswith("⚠️"), [own[:60], other])
        window(); W = pg.locator("#cFbNo .fbno")
        pg.fill("#cLink", NO); pg.wait_for_timeout(1300); chk(f"{w}: warned after pasting", W.count() == 1, W.inner_text() if W.count() else "")
        if SHOTS: pg.screenshot(path=f"{SHOTS}/warn{w}.png")
        chk(f"{w}: fits the screen", pg.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0)
        pg.fill("#cLink", OK); pg.wait_for_timeout(1300); chk(f"{w}: a public video clears it", W.count() == 0)
        pg.fill("#cLink", V); pg.wait_for_timeout(1500); chk(f"{w}: phone link opened only at the second try: still warned", W.count() == 1)
        n = len(st["asked"]); pg.fill("#cLink", POST); pg.wait_for_timeout(1000); chk(f"{w}: a normal Facebook post is not checked", len(st["asked"]) == n and W.count() == 0)
        pg.fill("#cLink", SHARE); pg.locator("[data-a=csend]").click(); pg.wait_for_timeout(1200); chk(f"{w}: Post pressed at once on a phone link: warned, not posted", W.count() == 1 and not st["sent"])
        pg.locator("[data-a=csend]").click(); pg.wait_for_timeout(800); chk(f"{w}: Post pressed again: posted", st["sent"] == [SHARE], st["sent"])
        window(); st["down"] = True; pg.fill("#cLink", OK + "9"); pg.locator("[data-a=csend]").click(); pg.wait_for_timeout(1200); chk(f"{w}: check not answering never blocks a post", len(st["sent"]) == 2, st["sent"])
        chk(f"{w}: no script errors", not errs, errs); c.close()
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED"); sys.exit(bool(fails))
