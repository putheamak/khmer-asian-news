"""LinkedIn posts in OUR page (this branch's docs/) with the real LinkedIn, on laptop, tablet and phone; then the tablet is turned
and the laptop zoomed: nothing blank, nothing loaded again, full width, no scrollbar, nothing cut. Pictures in shots/."""
import functools, http.server, json, subprocess, threading, time, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True); O = "http://127.0.0.1:8000"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory="docs")).serve_forever, daemon=True).start()
L = {"book": "https://www.linkedin.com/posts/mak-sithirith-26882140_30-years-of-works-turn-into-the-book-water-share-7531974757882155008-D50D",
     "khmer": "https://www.linkedin.com/posts/sun-phearen-231a8115b_hrcompliance-annualleave-laborlawcambodia-share-7537072127196307456-oRq6",
     "job": "https://www.linkedin.com/posts/international-partnerships-ugcPost-7540721173337276416-QfWc",
     "article": "https://www.linkedin.com/posts/the-hope-effect_the-hope-effect-battambang-cambodia-announcement-activity-6991428791713632258--m9U",
     "reshare": "https://www.linkedin.com/posts/nicole-luis-ab86b749_video-mara-uganda-sec-annual-event-2022-activity-7003355358018609152-FgXu",
     "telegram": "https://t.me/cambodianess/1", "facebook": "https://www.facebook.com/reel/1474160440998338/"}
INFO = {}
for l in list(L.values())[:5]:
    r = subprocess.run(["node", "--input-type=module", "-e", f"const m=await import('./server/src/index.js');console.log(await (await m.linkedinInfo({json.dumps(l)})).text())"], capture_output=True, text=True, timeout=60); INFO[l] = r.stdout.strip() or "{}"
POSTS = [{"id": 70 + i, "created": int(time.time()) - i * 9, "text": n, "link": l, "platform": "web", "status": "public", "user": {"id": 1, "name": "Mak"}} for i, (n, l) in enumerate(L.items())]
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, sizes in {"laptop zoom": [(1500, 1000), (1900, 1300), (3000, 1900), (1200, 800)], "tablet turn": [(800, 1280), (1280, 800), (800, 1280)], "phone turn": [(390, 844), (844, 390)]}.items():
        c = b.new_context(viewport={"width": sizes[0][0], "height": sizes[0][1]}, service_workers="block"); pg = c.new_page(); pg.on("pageerror", lambda e: print("SCRIPT ERROR", str(e)[:200])); N = {"n": 0}
        def route(r):
            u = r.request.url
            if "linkedin.com/embed" in u: N["n"] += 1
            if "/api/li" in u: return r.fulfill(body=INFO.get(urllib.parse.unquote(u.split("url=")[1]), "{}"), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
            if "/api/feed" in u: return r.fulfill(json={"posts": POSTS, "more": False}, headers={"Access-Control-Allow-Origin": "*"})
            if "/api/" in u and "linkedin" not in u: return r.abort()
            return r.continue_()
        c.route("**/*", route); pg.goto(O + "/"); pg.wait_for_timeout(3000)
        for i in range(7): pg.evaluate("id=>document.getElementById('ec-'+id).scrollIntoView({block:'start'})", 70 + i); pg.wait_for_timeout(3000)
        pg.wait_for_timeout(5000); n0 = N["n"]
        for k, (W, H) in enumerate(sizes):
            if k: pg.set_viewport_size({"width": W, "height": H}); pg.wait_for_timeout(2500)
            for i, n in enumerate(L):
                x = pg.evaluate("id=>{const e=document.getElementById('ec-'+id),x=e.querySelector('.fbx'),f=e.querySelector('iframe');const R=f&&f.getBoundingClientRect();return {card:e.clientWidth,h:x.offsetHeight,ready:x.classList.contains('ready'),fb:!!x.querySelector('.fb-post,.fb-video'),fw:R&&Math.round(R.width),fh:f&&f.offsetHeight,iw:f&&f.offsetWidth}}", 70 + i)
                fr = pg.query_selector(f"#ec-{70 + i} iframe"); real = None
                if fr and i < 5: real = fr.content_frame().evaluate("()=>{const a=document.querySelector('article');return a?a.offsetHeight:0}")
                ok = x["ready"] and x["h"] > 100 and (i >= 5 or (not x["fb"] and abs(x["fw"] - x["card"]) <= 3 and 0 <= x["fh"] - real <= 90)); bad += not ok
                print("OK  " if ok else "BAD ", name, W, n, x, "real", real, "spare", real and x["fh"] - real, flush=True)
                if n in ("book", "khmer", "job") and (k < 2): pg.evaluate("id=>{document.getElementById('ec-'+id).scrollIntoView({block:'start'});scrollBy(0,-120)}", 70 + i); pg.wait_for_timeout(400); pg.screenshot(path=str(out / f"{n}-{W}.png"))
        print("LOADED AGAIN", name, N["n"] - n0, "| sideways", pg.evaluate("document.documentElement.scrollWidth-innerWidth"), flush=True); c.close()
    b.close()
print("RESULT", bad, "bad")
