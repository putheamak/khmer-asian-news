"""Read-only (23 Dec): why some Facebook posts became giant blank boxes. Opens the LIVE site on a computer, finds the Facebook
posts of the feed, and follows the size of each Facebook frame second by second; then opens the same post in Facebook's plain
post plugin. Prints to the log; saves pictures to shots/. ONLY words of a post can be given: python tools/fb_height_probe.py "KPT,Fight Clubbing" """
import json, sys, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
WORDS = [w.strip() for w in (sys.argv[1] if len(sys.argv) > 1 else "").split(",") if w.strip()]
out = Path("shots"); out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1500, "height": 1900}, locale="km-KH"); pg = ctx.new_page()
    pg.goto("https://taprom.com/?shot=1", wait_until="load"); pg.wait_for_timeout(6000)
    API = "https://taprom.com"; posts, cur = [], ""
    for _ in range(6):
        d = pg.evaluate("async u=>await (await fetch(u)).json()", API + "/api/feed" + cur); posts += d["posts"]
        if not d.get("more") or not d["posts"]: break
        cur = "?before=" + str(d["posts"][-1]["id"])
    fb = [x for x in posts if "facebook.com" in (x.get("link") or "")]
    vid = lambda l: any(k in l for k in ("/reel/", "/video", "/watch", "fb.watch"))
    pick = [x for x in fb if any(w.lower() in (x.get("text") or "").lower() for w in WORDS)] if WORDS else [x for x in fb if not vid(x["link"])][:8]
    print(len(posts), "posts,", len(fb), "Facebook,", len([x for x in fb if not vid(x["link"])]), "not video; testing", len(pick), flush=True)
    for x in fb:                                                            # every video: does Facebook still give its picture?
        if vid(x["link"]):
            i = pg.evaluate("async u=>{const t=performance.now();const r=await fetch(u);const d=await r.json();d.ms=Math.round(performance.now()-t);return d}", API + "/api/fb?url=" + urllib.parse.quote(x["link"], safe=""))
            print("VIDEO", x["id"], x["link"][:90], "| picture", bool(i.get("thumb")), i.get("w"), i.get("h"), "|", i["ms"], "ms |", str({k: v for k, v in i.items() if k not in ("thumb", "title")})[:120], flush=True)
    # each post is opened as it is, then with a cure tried in the page (a style rule from the first moment)
    CURES = {"as it is": ""} if "live" in sys.argv[2:] else {"as it is": "", "width by rule": ".fbx.fp .fbs iframe{width:100%!important}.fbx.fp .fbs,.fbx.fp .fb-post,.fbx.fp .fb-post>span{width:100%!important;display:block}"}
    for x in pick:
        l = x["link"]; print("\nPOST", x["id"], x["created"], l, "|", (x.get("text") or "")[:70].replace("\n", " "), flush=True)
        for W, H in ((1500, 1900), (390, 844)):
            for name, css in CURES.items():
                c2 = b.new_context(viewport={"width": W, "height": H}, locale="km-KH"); t = c2.new_page()
                if css: t.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=" + json.dumps(css) + ";document.head.append(s)})")
                t.goto("https://taprom.com/?shot=1#u" + str(x["id"]), wait_until="load"); last = None; print("  --", W, name, flush=True)
                for s in range(14):
                    r = t.evaluate("""()=>{const b=document.querySelector('.fbx');const f=b&&b.querySelector('iframe');const R=f&&f.getBoundingClientRect();return b?[b.className,Math.round(b.offsetHeight),R?Math.round(R.width):0,R?Math.round(R.height):0,f?f.style.width+'/'+f.style.height:'']:null}""")
                    if r != last: print("  ", s, "s", r, flush=True); last = r
                    t.wait_for_timeout(1000)
                for fr in t.frames:
                    if "facebook.com" in fr.url and "plugins" in fr.url:
                        try: print("   inside:", fr.evaluate("()=>[innerWidth,innerHeight,document.body.offsetHeight,document.documentElement.scrollHeight]"), flush=True)
                        except Exception as e: print("   inside failed", str(e)[:100])
                t.screenshot(path=str(out / f"p{x['id']}-{W}-{'cure' if css else 'now'}.png")); c2.close()
    b.close()
