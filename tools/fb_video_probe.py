"""Read-only (23 Dec 22:26): what Facebook says about a video: our server's answer, and Facebook's own player in a real browser."""
import sys, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 520, "height": 900}, locale="en-US").new_page()
    for l in sys.argv[1].split(","):
        l = l.strip(); q = urllib.parse.quote(l, safe=""); i = l.rstrip("/").split("/")[-1]; print("\nVIDEO", l, flush=True)
        for k in range(3):
            r = pg.request.get("https://taprom.com/api/fb?url=" + q); print("  server:", r.status, r.text()[:260], flush=True); pg.wait_for_timeout(1500)
        r = pg.request.get("https://taprom.com/api/fb?fresh=1&url=" + q); print("  post window:", r.status, r.text()[:60], "| live page has the warning:", "pFbNo" in pg.request.get("https://taprom.com/").text(), flush=True)
        for href in (l, f"https://www.facebook.com/watch/?v={i}"):
            r = pg.goto("https://www.facebook.com/plugins/video.php?href=" + urllib.parse.quote(href, safe="") + "&show_text=false&width=400", wait_until="load"); pg.wait_for_timeout(5000)
            print("  player:", href[-40:], r.status, pg.evaluate("()=>[document.querySelectorAll('video').length,[...document.images].map(x=>x.naturalWidth+'x'+x.naturalHeight).slice(0,4),document.body.innerText.slice(0,220)]"), flush=True)
            pg.screenshot(path=str(out / f"v{i}-{'watch' if 'watch' in href else 'reel'}.png"))
    b.close()
