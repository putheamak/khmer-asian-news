"""Read-only: opens the LIVE Home twice like a reader (computer and phone) and keeps a diary: when each box shows, whether any
goes back to grey, how far the page jumps, empty or giant boxes; then the Telegram photos of radar stories. Pictures in shots/."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
DIARY = """window.LOG=[];window.CLS=0;try{new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)CLS+=e.value})).observe({type:'layout-shift',buffered:true})}catch(e){}
new MutationObserver(m=>m.forEach(x=>{const c=x.target.classList;if(c&&c.contains('fbx')){const a=/\\bready\\b/.test(x.oldValue||''),b=c.contains('ready');if(a!==b)LOG.push([Math.round(performance.now()),b?'shown':'BACK TO GREY',(x.target.dataset.link||x.target.dataset.tgl||(x.target.querySelector('[data-l]')||{dataset:{}}).dataset.l||'').slice(8,70),x.target.offsetHeight])}})).observe(document,{attributes:true,attributeOldValue:true,subtree:true,attributeFilter:['class']})"""
STATE = """()=>[...document.querySelectorAll('#col .fbx')].map(e=>[e.className.replace('fbx ',''),e.offsetHeight]).filter(x=>x[1]>1500||!/ready/.test(x[0]))"""
S = [s for s in json.load(open("docs/radar-new.json"))["stories"] if "t.me/" in str((s.get("media") or [{}])[0])][:3]
with sync_playwright() as p:
    b = p.chromium.launch()
    for W, H in ((1500, 1900), (390, 844)):
        c = b.new_context(viewport={"width": W, "height": H}, locale="km-KH"); c.add_init_script(DIARY)
        for n in (1, 2):
            pg = c.new_page(); pg.goto("https://taprom.com/?shot=1", wait_until="commit"); pg.wait_for_timeout(9000)
            print(f"\nHOME width {W}, opening {n}: page jump {pg.evaluate('CLS'):.3f}", flush=True)
            for x in pg.evaluate("LOG"): print("  ", x, flush=True)
            if n == 2:
                for k in range(14): pg.mouse.wheel(0, 1200); pg.wait_for_timeout(1500)
                pg.wait_for_timeout(5000); L = pg.evaluate("LOG")
                print("   after scrolling:", len([x for x in L if x[1] == "shown"]), "shown,", len([x for x in L if x[1] != "shown"]), "back to grey, tallest", max([x[3] for x in L] or [0]), "| still waiting or giant:", pg.evaluate(STATE), "| short lines:", pg.locator("#col .gone").count(), flush=True)
            pg.screenshot(path=str(out / f"home-{W}-{n}.png")); pg.close()
        for s in S:
            pg = c.new_page(); pg.goto("https://taprom.com/?shot=1#r" + s["key"], wait_until="load"); pg.wait_for_timeout(5000)
            print("STORY", s["media"][0]["link"], W, pg.evaluate("()=>{const e=document.querySelector('#col [data-tgl]');return e&&[e.className,e.offsetHeight]}"), pg.evaluate("LOG"), flush=True)
            pg.screenshot(path=str(out / f"tg-{s['key']}-{W}.png")); pg.close()
        c.close()
    b.close()
