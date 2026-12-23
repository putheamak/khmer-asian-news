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
    for x in pick:
        l = x["link"]; print("\nPOST", x["id"], x["created"], l, "|", (x.get("text") or "")[:70].replace("\n", " "), flush=True)
        t = ctx.new_page()
        t.goto("https://taprom.com/?shot=1#u" + str(x["id"]), wait_until="load")
        last = None
        for s in range(26):
            r = t.evaluate("""()=>{const b=document.querySelector('.fbx');const f=b&&b.querySelector('iframe');const R=f&&f.getBoundingClientRect();return b?[b.className,Math.round(b.offsetHeight),b.style.minHeight,R?Math.round(R.width):0,R?Math.round(R.height):0,f?f.style.cssText:'']:null}""")
            if r != last: print("  ", s, "s", r, flush=True); last = r
            t.wait_for_timeout(1000)
        t.screenshot(path=str(out / f"post-{x['id']}.png"))
        for fr in t.frames:
            if "facebook.com" in fr.url and "plugins" in fr.url:
                try: print("   inside:", json.dumps(fr.evaluate("()=>({h:document.documentElement.scrollHeight,body:document.body.offsetHeight,text:document.body.innerText.slice(0,300),url:location.href.slice(0,300)})"), ensure_ascii=False), flush=True)
                except Exception as e: print("   inside failed", str(e)[:100])
        t.goto("https://www.facebook.com/plugins/post.php?href=" + urllib.parse.quote(l, safe="") + "&show_text=true&width=500", wait_until="load"); t.wait_for_timeout(4000)
        print("   plain plugin:", t.evaluate("()=>[document.documentElement.scrollHeight,document.body.innerText.slice(0,300)]"), flush=True)
        t.screenshot(path=str(out / f"plugin-{x['id']}.png")); t.close()
    b.close()
