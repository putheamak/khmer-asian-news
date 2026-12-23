"""Read-only: the LinkedIn posts on the LIVE site."""
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); r = b.new_context().request
    for x in [x for x in r.get("https://taprom.com/api/feed").json()["posts"] if "linkedin.com" in (x.get("link") or "") or "lnkd.in" in (x.get("link") or "")]:
        for W, H in ((1500, 1500), (390, 844)):
            pg = b.new_context(viewport={"width": W, "height": H}, locale="km-KH").new_page(); pg.goto("https://taprom.com/?shot=1#u" + str(x["id"]), wait_until="load"); pg.wait_for_timeout(9000)
            print("LIVE", x["id"], x["link"][:120], W, pg.evaluate("id=>{const e=document.getElementById('ec-'+id);if(!e)return null;const f=e.querySelector('iframe');return [e.querySelector('.pbadge').textContent,(e.querySelector('.fbx')||{}).className,e.offsetHeight,f&&f.offsetHeight,f?'':e.textContent.slice(0,80)]}", x["id"]), flush=True); pg.screenshot(path=str(out / f"live{x['id']}-{W}.png"))
    print("NOW", [(x["id"], x["link"]) for x in r.get("https://taprom.com/api/feed").json()["posts"][:6]]); b.close()
