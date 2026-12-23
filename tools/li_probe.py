"""LinkedIn posts in OUR page (this branch's docs/) with the real LinkedIn: is the frame as tall as the post, is a book cover
whole? Post server played here; LinkedIn's parts read by the server's own code (node). Pictures in shots/."""
import functools, http.server, json, subprocess, sys, threading, time, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True); O = "http://127.0.0.1:8000"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory="docs")).serve_forever, daemon=True).start()
L = ["https://www.linkedin.com/posts/mak-sithirith-26882140_30-years-of-works-turn-into-the-book-water-share-7531974757882155008-D50D",
     "https://www.linkedin.com/posts/the-hope-effect_the-hope-effect-battambang-cambodia-announcement-activity-6991428791713632258--m9U",
     "https://www.linkedin.com/posts/nicole-luis-ab86b749_video-mara-uganda-sec-annual-event-2022-activity-7003355358018609152-FgXu",
     "https://www.linkedin.com/posts/cainkh_angelinvestors-investingeducation-program-activity-6917025560997085185-ITAR",
     "https://www.linkedin.com/in/mak-sithirith-26882140/"]
def node(code): return subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
INFO = {}
for l in L[:4]:
    r = node(f"const m=await import('./server/src/index.js');console.log(await (await m.linkedinInfo({json.dumps(l)})).text())"); INFO[l] = r.stdout.strip() or "{}"; print("INFO", l[-30:], INFO[l][:230], r.stderr[-200:], flush=True)
r = node("const m=await import('./server/src/index.js');console.log(await m.resolveLink('https://lnkd.in/p/gQJ2p46b'))"); print("SHORT LINK →", r.stdout.strip(), r.stderr[-200:], flush=True)
H = {"Access-Control-Allow-Origin": "*"}
POSTS = [{"id": 70 + i, "created": int(time.time()) - i * 9, "text": f"post {i}", "link": l, "platform": "web", "status": "public", "user": {"id": 1, "name": "Mak"}} for i, l in enumerate(L)]
with sync_playwright() as p:
    b = p.chromium.launch()
    for W, HH in ((1500, 1500), (390, 844), (340, 700)):
        c = b.new_context(viewport={"width": W, "height": HH}, service_workers="block"); pg = c.new_page(); pg.on("pageerror", lambda e: print("SCRIPT ERROR", str(e)[:200]))
        def route(r):
            u = r.request.url
            if "/api/li" in u: return r.fulfill(body=INFO.get(urllib.parse.unquote(u.split("url=")[1]), "{}"), content_type="application/json", headers=H)
            if "/api/feed" in u: return r.fulfill(json={"posts": POSTS, "more": False}, headers=H)
            if "/api/" in u and "linkedin" not in u: return r.abort()
            return r.continue_()
        c.route("**/*", route); pg.goto(O + "/"); pg.wait_for_timeout(3000)
        for i in range(5):
            pg.evaluate("id=>document.getElementById('ec-'+id).scrollIntoView({block:'start'})", 70 + i); pg.wait_for_timeout(6000)
            pg.evaluate("id=>{document.getElementById('ec-'+id).scrollIntoView({block:'start'});scrollBy(0,-130)}", 70 + i); pg.wait_for_timeout(500)
            box = pg.evaluate("id=>{const e=document.getElementById('ec-'+id),x=e.querySelector('.fbx'),f=e.querySelector('iframe');return {badge:e.querySelector('.pbadge').textContent,cls:x&&x.className,h:x&&x.offsetHeight,frame:f&&[f.offsetWidth,f.offsetHeight,f.style.transform],text:f?'':e.textContent.slice(0,90)}}", 70 + i)
            fr = pg.query_selector(f"#ec-{70 + i} iframe"); real = fr and fr.content_frame().evaluate("()=>{const a=document.querySelector('article');return a?a.offsetHeight:null}")
            print("BOX", W, L[i][-22:], box, "REAL", real, "spare", box["frame"] and real and box["frame"][1] - real, flush=True); pg.screenshot(path=str(out / f"li{i}-{W}.png"))
        print("SIDEWAYS", W, pg.evaluate("document.documentElement.scrollWidth-innerWidth"), flush=True); c.close()
    b.close()
