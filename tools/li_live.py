"""Read-only: the LIVE site's own feed on a tablet that is turned and a laptop that is zoomed: any open card blank or not full width?"""
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True); bad = 0
JS = """()=>[...document.querySelectorAll('#col .fbx.on')].map(e=>{const c=e.closest('.ecard'),f=e.querySelector('iframe'),i=e.querySelector('img'),R=f&&f.getBoundingClientRect(),r=e.getBoundingClientRect();const li=e.classList.contains('sx-linkedin');
 return {id:c?c.id:'story',app:e.className.match(/sx-\\w+/)?.[0]||'facebook',near:r.bottom>-1000&&r.top<innerHeight+1000,h:e.offsetHeight,blank:!e.classList.contains('gone')&&(!(f||i)||e.offsetHeight<100||(e.className.includes('sx-')&&!!e.querySelector('.fb-post,.fb-video'))),narrow:li&&!!f&&Math.abs(R.width-e.clientWidth)>4}})"""
with sync_playwright() as p:
    b = p.chromium.launch(); r = b.new_context().request; ids = [x["id"] for x in r.get("https://taprom.com/api/feed").json()["posts"] if "linkedin.com" in (x.get("link") or "")]
    print("LinkedIn posts in the feed:", ids, "| new version:", "24 Dec (Mak: cards went blank" in r.get("https://taprom.com/").text(), flush=True)
    for name, sizes in {"tablet": [(800, 1280), (1280, 800), (800, 1280)], "laptop": [(1500, 900), (3000, 1800), (1100, 700)]}.items():
        pg = b.new_context(viewport={"width": sizes[0][0], "height": sizes[0][1]}, locale="km-KH").new_page(); pg.goto("https://taprom.com/?shot=1", wait_until="load"); pg.wait_for_timeout(4000)
        for k in range(40):
            pg.evaluate("scrollBy(0,1500)"); pg.wait_for_timeout(700)
        for i in ids:
            if pg.evaluate("i=>{const e=document.getElementById('ec-'+i);e&&e.scrollIntoView({block:'center'});return !!e}", i): pg.wait_for_timeout(3500)
        for k, (W, H) in enumerate(sizes):
            if k: pg.set_viewport_size({"width": W, "height": H}); pg.wait_for_timeout(5000)
            x = pg.evaluate(JS); B = [y for y in x if y["blank"] or y["narrow"]]; bad += len(B); apps = {}
            for y in x: apps[y["app"]] = apps.get(y["app"], 0) + 1
            print("LIVE", name, W, "open cards", len(x), apps, "| blank or narrow:", B, flush=True)
        pg.close()
    print("RESULT", bad, "bad"); b.close()
(out / "note.txt").write_text("live check")
