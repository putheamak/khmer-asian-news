"""Player lab (19 Dec, read only): real Facebook video players in a real browser, to decide how our site shows them.
Answers: (1) where the thin white line at the player's edge comes from and whether clipping 1 px removes it; (2) does the
Facebook player fill a bigger box when the frame is resized (full screen, phone turned sideways); (3) after a tap, does
the video start muted, and can the player be unmuted (Facebook's JavaScript player). Runs on GitHub's machine (this
sandbox cannot open Facebook). Writes lab/*.png and lab/results.json; changes nothing on the site."""
import json, os, re, threading, http.server, functools, urllib.request
from playwright.sync_api import sync_playwright

OUT = "lab"; os.makedirs(OUT, exist_ok=True)
feed = json.load(urllib.request.urlopen(urllib.request.Request("https://taprom.com/api/feed", headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
links = []
for p in feed.get("posts", []):
    for u in [p.get("link") or ""] + re.findall(r"https?://\S+", p.get("text") or ""):
        if re.search(r"facebook\.com/(.*/)?(videos?/|reels?/|watch|share/[rv]/)|fb\.watch", u) and u not in links:
            links.append(u)
print("posts in the feed:", len(feed.get("posts", [])), "| platforms:", sorted({p.get("platform") or "-" for p in feed.get("posts", [])}))
print("facebook links:", [p.get("link") for p in feed.get("posts", []) if "facebook" in (p.get("link") or "")][:8])
links = links[:3]
print("Facebook video links from the site:", links)

FB = lambda l, w, h, auto: (f"https://www.facebook.com/plugins/video.php?href={urllib.parse.quote(l, safe='')}&show_text=false"
                            f"&autoplay={'true' if auto else 'false'}&allowfullscreen=true&width={w}&height={h}")
import urllib.parse
ALLOW = "autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share; fullscreen"
page = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><body style='margin:0;background:#0f1730'>"]
for i, l in enumerate(links):
    for name, w, h in (("wide", 380, 214), ("card", 380, 320)):
        page.append(f"<div id='plain{i}{name}' style='display:inline-block;margin:12px;background:#0f1730'><iframe src='{FB(l, w, h, False)}' width={w} height={h} style='border:0;display:block' allow='{ALLOW}'></iframe></div>")
        page.append(f"<div id='clip{i}{name}' style='display:inline-block;margin:12px;width:{w}px;height:{h}px;overflow:hidden;border-radius:10px;background:#000'>"
                    f"<iframe src='{FB(l, w + 2, h + 2, False)}' width={w + 2} height={h + 2} style='border:0;display:block;margin:-1px' allow='{ALLOW}'></iframe></div>")
    page.append(f"<div id='grow{i}' style='margin:12px;background:#000;display:inline-block'><iframe id='growf{i}' src='{FB(l, 380, 214, False)}' width=380 height=214 style='border:0;display:block' allow='{ALLOW}'></iframe></div>")
    page.append(f"<div style='margin:12px'><button id='go{i}' style='font-size:20px'>▶ {i}</button><div id='auto{i}' style='width:380px;height:214px;background:#000'></div></div>")
# Facebook's JavaScript player: can it be unmuted after a tap?
page.append("""<div id="fb-root"></div><div id="sdkbox" style="margin:12px;width:380px"></div>
<script>window.RES={};window.fbAsyncInit=function(){FB.init({xfbml:false,version:'v19.0'});
FB.Event.subscribe('xfbml.ready',function(m){if(m.type==='video'){window.PL=m.instance;RES.sdkReady=true;
 PL.subscribe('startedPlaying',function(){RES.started=true});}})};
function sdkLoad(l){document.getElementById('sdkbox').innerHTML='<div class="fb-video" data-href="'+l+'" data-width="380" data-allowfullscreen="true" data-autoplay="false"></div>';FB.XFBML.parse(document.getElementById('sdkbox'))}
</script><script async defer src="https://connect.facebook.net/en_US/sdk.js"></script>""")
open(f"{OUT}/lab.html", "w").write("\n".join(page))

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8080), functools.partial(Q, directory=OUT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

def edge(png):
    """brightness of the outermost columns/rows (white line = bright edge next to dark video)"""
    from PIL import Image
    im = Image.open(png).convert("L"); W, H = im.size; px = im.load()
    col = lambda x: sum(px[x, y] for y in range(H)) / H
    row = lambda y: sum(px[x, y] for x in range(W)) / W
    return {"right": [round(col(W - k)) for k in (1, 2, 3)], "left": [round(col(k)) for k in (0, 1, 2)],
            "bottom": [round(row(H - k)) for k in (1, 2, 3)], "top": [round(row(k)) for k in (0, 1, 2)]}

res = {"links": links}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=document-user-activation-required"])
    for dpr in (2.625, 2):   # Android phone and tablet pixel ratios (fractions make the edge line)
        pg = b.new_context(viewport={"width": 412, "height": 900}, device_scale_factor=dpr, is_mobile=True, has_touch=True).new_page()
        pg.goto("http://127.0.0.1:8080/lab.html"); pg.wait_for_timeout(9000)
        for i in range(len(links)):
            for kind in ("plain", "clip"):
                for name in ("wide", "card"):
                    el = pg.locator(f"#{kind}{i}{name}")
                    if el.count():
                        f = f"{OUT}/{kind}{i}{name}_dpr{dpr}.png"; el.screenshot(path=f); res[f"{kind}{i}{name}_dpr{dpr}"] = edge(f)
        if dpr == 2:
            # grow the frame after it loaded (full screen sideways): does the player fill it?
            for i in range(len(links)):
                pg.evaluate(f"()=>{{const f=document.getElementById('growf{i}');f.width=880;f.height=495;f.style.width='880px';f.style.height='495px'}}")
            pg.set_viewport_size({"width": 920, "height": 900}); pg.wait_for_timeout(4000)
            for i in range(len(links)):
                pg.locator(f"#grow{i}").screenshot(path=f"{OUT}/grow{i}.png")
            # tap ▶ then load the player with autoplay (what our site does)
            for i, l in enumerate(links):
                pg.evaluate(f"""()=>document.getElementById('go{i}').onclick=()=>{{document.getElementById('auto{i}').innerHTML='<iframe src="{FB(l, 380, 214, True)}" width=380 height=214 style="border:0" allow="{ALLOW}"></iframe>'}}""")
                pg.click(f"#go{i}")
            pg.wait_for_timeout(9000)
            for i in range(len(links)):
                pg.locator(f"#auto{i}").screenshot(path=f"{OUT}/autoplay{i}.png")
            # the JavaScript player: tap → play() + unmute()
            if links:
                pg.evaluate("l=>sdkLoad(l)", links[0]); pg.wait_for_timeout(8000)
                res["sdk_ready"] = pg.evaluate("()=>!!window.PL")
                if res["sdk_ready"]:
                    pg.evaluate("()=>{const b=document.createElement('button');b.id='sdkgo';b.textContent='▶ sdk';b.onclick=()=>{PL.play();PL.unmute()};document.body.prepend(b)}")
                    pg.click("#sdkgo"); pg.wait_for_timeout(6000)
                    res["sdk_after_tap"] = pg.evaluate("()=>({muted:PL.isMuted(),pos:PL.getCurrentPosition(),started:!!RES.started,volume:PL.getVolume()})")
                    pg.locator("#sdkbox").screenshot(path=f"{OUT}/sdk.png")
        pg.close()
    b.close()
srv.shutdown()
json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
