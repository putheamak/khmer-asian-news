"""Player lab 2 (19 Dec, read only): in real Google Chrome (has the video codecs), Facebook's JavaScript player:
tap ▶ → play() + unmute() → does it play WITH sound? Scroll away → pause() → does it stop? Writes lab/results2.json."""
import json, os, re, threading, http.server, functools, urllib.request
from playwright.sync_api import sync_playwright
OUT = "lab"; os.makedirs(OUT, exist_ok=True)
feed = json.load(urllib.request.urlopen(urllib.request.Request("https://taprom.com/api/feed", headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
links = [p["link"] for p in feed.get("posts", []) if re.search(r"facebook\.com/(.*/)?(videos?/|reels?/|watch|share/[rv]/)", p.get("link") or "")][:2]
html = """<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><body style='margin:0;background:#0f1730'>
<button id=go style='font-size:22px;margin:10px'>▶</button><div id=box style='width:380px;margin:10px'></div><div style='height:3000px'></div>
<div id=fb-root></div><script>window.R={log:[]};window.fbAsyncInit=function(){FB.init({xfbml:false,version:'v19.0'});
FB.Event.subscribe('xfbml.ready',function(m){if(m.type==='video'){window.PL=m.instance;R.ready=true;
 ['startedPlaying','paused','finishedPlaying','error'].forEach(function(ev){PL.subscribe(ev,function(){R.log.push(ev)})});}})};
function load(l){document.getElementById('box').innerHTML='<div class="fb-video" data-href="'+l+'" data-width="380" data-allowfullscreen="true"></div>';FB.XFBML.parse(document.getElementById('box'))}
document.getElementById('go').onclick=function(){PL.play();PL.unmute()};
</script><script async defer src='https://connect.facebook.net/en_US/sdk.js'></script>"""
open(f"{OUT}/lab2.html", "w").write(html)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8080), functools.partial(Q, directory=OUT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
res = {"links": links, "runs": []}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=document-user-activation-required"])
    for l in links:
        pg = b.new_context(viewport={"width": 412, "height": 860}, is_mobile=True, has_touch=True, device_scale_factor=2).new_page()
        pg.goto("http://127.0.0.1:8080/lab2.html"); pg.wait_for_timeout(5000); pg.evaluate("l=>load(l)", l); pg.wait_for_timeout(8000)
        r = {"link": l, "ready": pg.evaluate("()=>!!window.PL")}
        if r["ready"]:
            pg.tap("#go"); pg.wait_for_timeout(7000)
            r["after_tap"] = pg.evaluate("()=>({muted:PL.isMuted(),volume:PL.getVolume(),pos:PL.getCurrentPosition(),log:R.log.slice()})")
            pg.screenshot(path=f"{OUT}/lab2_playing_{len(res['runs'])}.png")
            pg.mouse.wheel(0, 2500); pg.evaluate("()=>PL.pause()"); pg.wait_for_timeout(1500)
            a = pg.evaluate("()=>PL.getCurrentPosition()"); pg.wait_for_timeout(3000); bb = pg.evaluate("()=>PL.getCurrentPosition()")
            r["after_pause"] = {"pos_then": a, "pos_3s_later": bb, "log": pg.evaluate("()=>R.log.slice()")}
        res["runs"].append(r); pg.close()
    b.close()
srv.shutdown(); json.dump(res, open(f"{OUT}/results2.json", "w"), indent=1); print(json.dumps(res, indent=1))
