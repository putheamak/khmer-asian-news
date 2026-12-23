"""Read-only (23 Dec): follows the Telegram photo boxes of the live radar feed second by second (how long are they blank?)."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
S = [s for s in json.load(open("docs/radar-new.json"))["stories"] if "t.me/" in str((s.get("media") or [{}])[0])][:5]
JS = """()=>{const b=document.querySelector('.tgembed');if(!b)return null;const f=b.querySelector('iframe');return [b.className,b.offsetHeight,b.dataset.tg||'',f?[f.offsetWidth,f.offsetHeight,f.style.cssText.slice(0,120)]:0]}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for i, s in enumerate(S):
        for W, H in ((1500, 1900), (390, 844)):
            pg = b.new_context(viewport={"width": W, "height": H}, locale="km-KH").new_page()
            pg.on("requestfailed", lambda r: "telegram" in r.url and print("   FAILED", r.url[:120], r.failure))
            pg.on("response", lambda r: ("telegram" in r.url or "t.me" in r.url) and r.status >= 400 and print("   HTTP", r.status, r.url[:120]))
            pg.goto("https://taprom.com/?shot=1#r" + s["key"], wait_until="load"); last = None
            print("\nSTORY", s["key"], s["media"][0]["link"], W, flush=True)
            for k in range(30):
                r = pg.evaluate(JS)
                if r != last: print("  ", k / 2, "s", r, flush=True); last = r
                pg.wait_for_timeout(500)
            for fr in pg.frames:
                if "t.me" in fr.url:
                    try: print("   inside:", json.dumps(fr.evaluate("()=>({t:document.body.innerText.slice(0,160),cls:document.body.className,h:document.body.offsetHeight,ph:[...document.querySelectorAll('.tgme_widget_message_photo_wrap,video')].map(x=>[x.offsetWidth,x.offsetHeight])})"), ensure_ascii=False), fr.url[:120], flush=True)
                    except Exception as e: print("   inside failed", str(e)[:120])
            pg.screenshot(path=str(out / f"tg{i}-{W}.png")); pg.context.close()
    b.close()
