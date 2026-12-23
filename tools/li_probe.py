"""Read-only: how LinkedIn's official embed answers for the newest LinkedIn posts of the live site (or a link given)."""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1000, "height": 1400}); pg = c.new_page(); B = "https://taprom.com"
    L = [a for a in sys.argv[1:] if a.startswith("http")]
    for x in pg.request.get(B + "/api/feed").json()["posts"]:
        if "linkedin.com" in (x.get("link") or "") or "lnkd.in" in (x.get("link") or ""): print("POST", x["id"], x.get("platform"), x["link"], flush=True); L.append(x["link"])
    for l in dict.fromkeys(L):
        m = re.search(r"(activity|share|ugcPost)[-:](\d{15,22})", l); print("LINK", l, m and m.groups(), flush=True)
        if not m:
            r = pg.goto(l, wait_until="domcontentloaded"); print("  opens", r.status, pg.url[:250]); m = re.search(r"(activity|share|ugcPost)[-:](\d{15,22})", pg.url)
            if not m: continue
        for k in dict.fromkeys([m[1], "activity", "share", "ugcPost"]):
            for w in (500, 350):
                u = f"https://www.linkedin.com/embed/feed/update/urn:li:{k}:{m[2]}"
                pg.goto("https://taprom.com/about.html"); pg.evaluate("""([u,w])=>{window.M=[];addEventListener('message',e=>{if(/linkedin/.test(e.origin))M.push(JSON.stringify(e.data).slice(0,160))});document.body.innerHTML='';const f=document.createElement('iframe');f.src=u;f.style.cssText='border:0;height:1300px;width:'+w+'px';document.body.append(f)}""", [u, w]); pg.wait_for_timeout(6000)
                fr = [f for f in pg.frames if "linkedin.com" in f.url]
                for f in fr[:1]:
                    try: print("  ", k, w, f.url[:110], f.evaluate("()=>[document.documentElement.scrollHeight,document.body.offsetHeight,(document.querySelector('article')||{}).offsetHeight||0,[...document.images].map(i=>i.naturalWidth+'x'+i.naturalHeight).slice(0,5),document.body.innerText.slice(0,200)]"), "messages", pg.evaluate("M")[:3], flush=True)
                    except Exception as e: print("   fail", str(e)[:150], flush=True)
                if not fr: print("  ", k, w, "no frame", flush=True)
                pg.screenshot(path=str(out / f"li-{k}-{w}.png"))
    b.close()
