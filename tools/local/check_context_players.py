"""19 Dec (Mak): hashtag context visible on phones/tablets, Home = fresh start, players pause when scrolled away,
Facebook frame clipped (no edge line). Needs the local post server (see check_reader_paging.py) with #hashtag posts.
Run: python3 tools/local/check_context_players.py docs"""
import sys, threading, http.server, functools, json, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
posts = json.load(urllib.request.urlopen(LOCAL + "/api/feed"))["posts"]
TAG = next(w for p in posts for w in (p["text"] or "").split() if w.startswith("#"))[1:]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else ""))
    if not ok: fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    for size, vp in (("phone", {"width": 412, "height": 900}), ("tablet", {"width": 800, "height": 1280})):
        print("==", size)
        ctx = b.new_context(viewport=vp, service_workers="block", is_mobile=True, has_touch=True); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if "/api/fb?" in u: return r.fulfill(content_type="application/json", body=json.dumps({"thumb": "http://localhost:8000/icon-192.png", "w": 1280, "h": 720, "title": "t"}))
            if u.endswith("/clip.mp4"): return r.fulfill(path="/tmp/clip.mp4", content_type="video/mp4")
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route); pg.goto("http://localhost:8000/index.html"); pg.wait_for_timeout(3000)
        pg.evaluate("()=>document.querySelector('[data-feed=latest]').click()"); pg.wait_for_timeout(800)
        # tap a hashtag in a post
        pg.evaluate("t=>{const b=document.createElement('button');b.className='htag';b.dataset.htag=t;b.textContent='#'+t;document.querySelector('#col article').prepend(b);b.click()}", TAG); pg.wait_for_timeout(1500)
        title = pg.evaluate("()=>{const h=document.querySelector('.toph h1,.toph .ttl,header h1');return h?h.textContent.trim():''}")
        chk("hashtag shown in the title", ("#" + TAG) in title, title)
        chk("context bar above the results", pg.locator(".ctxbar").count() == 1 and ("#" + TAG) in pg.inner_text(".ctxbar"), pg.inner_text(".ctxbar") if pg.locator(".ctxbar").count() else "")
        chk("no keyboard (nothing focused)", pg.evaluate("()=>!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)"))
        n_tag = pg.locator("#col article.up").count()
        pg.screenshot(path=f"/tmp/ctx_{size}.png")
        # Home clears it
        pg.evaluate("()=>document.querySelector('.ni[data-view=home]').click()"); pg.wait_for_timeout(1500)
        title2 = pg.evaluate("()=>{const h=document.querySelector('.toph h1,.toph .ttl,header h1');return h?h.textContent.trim():''}")
        chk("Home: hashtag cleared", pg.locator(".ctxbar").count() == 0 and ("#" + TAG) not in title2, title2)
        other = pg.evaluate("t=>[...document.querySelectorAll('#col article')].filter(a=>!a.innerText.includes('#'+t)).length", TAG)
        chk("Home: posts without the hashtag are back", other > 0, f"{other} other posts on screen")
        pg.evaluate("()=>scrollTo(0,0)"); pg.evaluate("()=>document.querySelector('.ni[data-view=home]').click()"); pg.wait_for_timeout(2500)
        chk("Home again at the top: refresh (toast)", "ទាន់សម័យហើយ" in pg.inner_text("body") or "up to date" in pg.inner_text("body"))
        # an uploaded video plays, then the reader scrolls away
        pg.evaluate("()=>{const a=document.querySelector('#col article');a.insertAdjacentHTML('afterbegin','<div class=umedia><video id=tv src=/clip.mp4 controls playsinline muted></video></div>');scrollTo(0,a.getBoundingClientRect().top+scrollY-60)}")
        pg.wait_for_timeout(500); pg.evaluate("()=>document.getElementById('tv').play()"); pg.wait_for_timeout(1500)
        chk("uploaded video playing", pg.evaluate("()=>!document.getElementById('tv').paused"))
        pg.evaluate("()=>scrollBy(0,3000)"); pg.wait_for_timeout(1200)
        chk("scrolled away → paused", pg.evaluate("()=>document.getElementById('tv').paused"))
        # a Facebook player (simple frame) scrolled away → back to its picture with ▶
        pg.evaluate("""()=>{const a=document.querySelector('#col article');a.insertAdjacentHTML('beforeend','<div class="fbx" id="tfb"><button class="ttb fbc" data-a="fbplay" data-l="https://www.facebook.com/watch/?v=1" style="width:300px;height:170px;display:block"></button></div>');
          scrollTo(0,a.getBoundingClientRect().top+scrollY-60)}"""); pg.wait_for_timeout(400)
        pg.evaluate("()=>fbPlay?0:0") if False else None
        pg.click("#tfb .fbc"); pg.wait_for_timeout(800)
        clip = pg.evaluate("()=>{const s=document.querySelector('#tfb .fbs'),f=s&&s.querySelector('iframe');if(!f)return null;const a=s.getBoundingClientRect(),c=f.getBoundingClientRect();return {box:[a.width,a.height],frame:[c.width,c.height],overflow:getComputedStyle(s).overflow,bg:getComputedStyle(s).backgroundColor}}")
        chk("Facebook frame 1 px bigger inside a clipped black box", bool(clip) and clip["frame"][0] == clip["box"][0] + 2 and clip["overflow"] == "hidden" and clip["bg"] == "rgb(0, 0, 0)", clip)
        pg.evaluate("()=>scrollBy(0,3000)"); pg.wait_for_timeout(1200)
        chk("Facebook scrolled away → stopped, picture with ▶ again", pg.evaluate("()=>!!document.querySelector('#tfb .fbc')&&!document.querySelector('#tfb iframe')"))
        chk("page errors", not errs, errs)
        ctx.close()
    b.close()
srv.shutdown(); print("FAIL: " + ", ".join(fails) if fails else "OK"); sys.exit(1 if fails else 0)
