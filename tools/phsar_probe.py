"""Read-only (24 Dec): Phsar Thmei with the real Facebook/TikTok/YouTube/Google: the server's own code (node) reads pictures and a Google
Maps link; the players of docs/deals/link.js open in a real browser. "live" = also look at taprom.com/deals/."""
import json, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
def node(c):
    r = subprocess.run(["node", "--input-type=module", "-e", "const m=await import('./server/src/index.js');" + c], capture_output=True, text=True, timeout=90); return (r.stdout.strip() or r.stderr[-200:])[:400]
print("MAP", node("console.log(await (await m.mapLink('https://maps.app.goo.gl/v9YPFvz7iSLRJt6J9?g_st=ic')).text())"), flush=True)
print("REDIRECTS", node("let u='https://maps.app.goo.gl/v9YPFvz7iSLRJt6J9?g_st=ic';for(let i=0;i<4;i++){const r=await fetch(u,{redirect:'manual',headers:{'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0'}});const l=r.headers.get('location');console.log(r.status,(l||'').slice(0,260));if(!l)break;u=new URL(l,u).toString()}"), flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 520, "height": 950}); q = c.request; seen = []
    cur = ""
    for _ in range(6):
        d = q.get("https://taprom.com/api/feed" + cur).json(); seen += [x.get("link") or "" for x in d["posts"]]
        if not d.get("more"): break
        cur = "?before=" + str(d["posts"][-1]["id"])
    fb = [l for l in seen if "facebook.com" in l]; posts = [l for l in fb if "/posts/" in l or "/photo" in l or "permalink" in l][:6]; reels = [l for l in fb if "/reel/" in l][:2]
    for l in posts + reels: print("PICTURE", l[:100], node(f"const r=await m.facebookVideoInfo({json.dumps(l)});const d=await r.json();console.log(JSON.stringify({{code:d.code,thumb:(d.thumb||'').slice(0,50),w:d.w,h:d.h}}))"), flush=True)
    T = [l for l in seen if "tiktok.com" in l][:1] + [l for l in seen if "youtu" in l][:1] + [l for l in seen if "instagram.com" in l][:1]
    pg = c.new_page()
    for i, l in enumerate(reels[:1] + posts[:1] + T):
        pg.goto("https://taprom.com/about.html"); pg.add_script_tag(path="docs/deals/link.js")
        r = pg.evaluate("l=>{const p=LinkPost.player(l,480,{});if(!p)return null;document.body.innerHTML='';if(p.sdk){const x=document.createElement('div');x.style.width='500px';document.body.append(x);LinkPost.fbPost(x,l,500).catch(()=>{x.textContent='FAILED'});return {src:'sdk'}}const f=document.createElement('iframe');f.src=p.src;f.allow='autoplay; encrypted-media; fullscreen';f.style.cssText='border:0;width:480px;height:'+(p.height||Math.min(780,480/p.ratio))+'px';document.body.append(f);return p}", l); pg.wait_for_timeout(9000)
        if r and r["src"] == "sdk": print("PHOTO POST", l[:80], pg.evaluate("()=>{const f=document.querySelector('.fb-post iframe');return f?[f.offsetWidth,f.offsetHeight]:document.body.textContent.slice(0,40)}"), flush=True)
        fr = [f for f in pg.frames if f != pg.main_frame]; t = ""
        try: t = fr[0].evaluate("()=>[document.querySelectorAll('video').length,document.body.innerText.slice(0,120)]")
        except Exception as e: t = str(e)[:100]
        print("PLAYER", l[:90], r and r["src"][:80], t, flush=True); pg.screenshot(path=str(out / f"pl{i}.png"))
    if "live" in sys.argv:
        for W in (390, 1300):
            g = b.new_context(viewport={"width": W, "height": 1000}).new_page(); E = []; g.on("pageerror", lambda e: E.append(str(e)[:150])); g.goto("https://taprom.com/deals/", wait_until="load"); g.wait_for_timeout(5000)
            d = q.get("https://taprom.com/api/deals").json(); print("LIVE", W, "cards", g.locator("article.card").count(), "of", len(d["deals"]), "min", d.get("min_order"), "first", {k: d["deals"][0].get(k) for k in ("min_qty", "can_order", "checked")} if d["deals"] else None, "link.js", g.evaluate("typeof LinkPost"), "errors", E, flush=True)
            print("WORDS", W, {k: k in g.inner_text("#list") for k in ("ទៅទីតាំង", "ផ្លូវទៅ", "ផ្ទៀតផ្ទាត់តម្លៃរួចរាល់", "ទំព័រហាង")}, "management shown to a reader:", g.locator(".mgr").count(), flush=True)
            g.screenshot(path=str(out / f"deals-{W}.png"))
    b.close()
