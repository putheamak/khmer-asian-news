"""Facebook video = light card (14 Dec): picture + title + ▶, player only on tap, same size; ⛶ works; no picture → player."""
import sys, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8771), functools.partial(Q, directory=DOCS))
threading.Thread(target=srv.serve_forever, daemon=True).start()
PIC = sys.argv[2]
FAKE_FB = "window.FB={XFBML:{parse:(el,cb)=>{el.querySelectorAll('.fb-video,.fb-post').forEach(d=>{const f=document.createElement('iframe');f.title='sdkplayer';f.style.cssText='width:380px;height:214px;border:0';d.appendChild(f)});cb&&cb()}}};"
res = []
def check(n, ok, info=""): res.append(ok); print(("PASS " if ok else "FAIL ") + n, info)
def route(r):
    u = r.request.url
    if "/api/fb" in u:
        body = {"thumb": "http://127.0.0.1:8771/" + PIC, "w": 1280, "h": 720, "title": "Jensen Huang on AI chips in Asia"} if "nopic" not in u else {"thumb": None}
        return r.fulfill(status=200, content_type="application/json", body=json.dumps(body), headers={"Access-Control-Allow-Origin": "*"})
    if "facebook.com/plugins" in u: return r.fulfill(status=200, content_type="text/html", body="<body style='background:#123'>player</body>")
    return r.continue_() if u.startswith("http://127.0.0.1") else r.abort()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    reqs = []; pg.on("request", lambda q: reqs.append(q.url)); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.route("**/*", route); pg.add_init_script(FAKE_FB)
    pg.goto("http://127.0.0.1:8771/index.html", wait_until="load"); pg.wait_for_timeout(2500)
    def card(i, link):
        pg.evaluate(f"""()=>{{const c=document.createElement('div');c.className='ecard';c.id='c{i}';
          c.innerHTML='<div class="ehead"><button class="efs" data-a="vfull" data-l="{link}" data-p="facebook">⛶</button></div><div class="fbx fv" id="b{i}"></div>';
          document.getElementById('col').prepend(c);fbCard(document.getElementById('b{i}'),'{link}')}}""")
    card(1, "https://www.facebook.com/nvidia/videos/123/"); pg.wait_for_timeout(1500)
    m = pg.evaluate("()=>{const b=document.querySelector('#b1 .fbc'),r=b.getBoundingClientRect();return {img:!b.querySelector('img').hidden,cap:b.querySelector('.ttcap').textContent,w:Math.round(r.width),h:Math.round(r.height),iframes:document.querySelectorAll('#b1 iframe').length}}")
    check("card shows the video's picture + title, no player yet", m["img"] and "Jensen" in m["cap"] and m["iframes"] == 0 and abs(m["w"] / m["h"] - 16 / 9) < .05, m)
    fbr = [u[:80] for u in reqs if ("facebook" in u or "fbcdn" in u) and "/api/fb" not in u]
    check("nothing from Facebook loaded before the tap", not fbr, fbr[:3])
    pg.click("#b1 .fbc"); pg.wait_for_timeout(800)
    m2 = pg.evaluate("()=>{const f=document.querySelector('#b1 iframe'),r=f.getBoundingClientRect();return {src:f.src.slice(0,60),w:Math.round(r.width),h:Math.round(r.height)}}")
    check("tap → Facebook's player in the same place and size", "plugins/video.php" in m2["src"] and abs(m2["w"] - m["w"]) <= 1 and abs(m2["h"] - m["h"]) <= 1, m2)
    check("autoplay asked", pg.evaluate("document.querySelector('#b1 iframe').src.includes('autoplay=true')"))
    card(2, "https://www.facebook.com/reel/987/"); pg.wait_for_timeout(1500)
    pg.click("#c2 .efs", force=True); pg.wait_for_timeout(800)
    m3 = pg.evaluate("()=>{const b=document.getElementById('b2');return {vfs:b.classList.contains('vfs'),player:!!b.querySelector('iframe'),back:!!b.querySelector('.vfsx')}}")
    check("⛶ on a card: player starts and fills the screen", all(m3.values()), m3)
    pg.click("#b2 .vfsx"); pg.wait_for_timeout(400)
    card(3, "https://www.facebook.com/x/videos/nopic/"); pg.wait_for_timeout(4500)
    check("no picture → the player as before", pg.evaluate("!!document.querySelector('#b3 .fb-video')"))
    check("no page errors", not errs, errs[:2])
    b.close()
srv.shutdown(); sys.exit(0 if all(res) else 1)
