"""Read-only: the newest posts' Facebook links on the live site, and what the post window's check says about each (3 tries)."""
import time, urllib.parse
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(locale="en-US").new_page(); B = "https://taprom.com"
    for x in pg.request.get(B + "/api/feed").json()["posts"][:8]:
        l = x.get("link") or ""; print("\nPOST", x["id"], x["created"], x["user"]["name"], x.get("kind"), repr(l), "|", (x.get("text") or "")[:50].replace("\n", " "), flush=True)
        if "facebook.com" not in l and "fb." not in l: continue
        for k in range(3):
            t0 = time.time(); r = pg.request.get(B + "/api/fb?fresh=1&url=" + urllib.parse.quote(l, safe="")); print("   check:", round(time.time() - t0, 1), "s", r.status, r.text()[:90], flush=True); pg.wait_for_timeout(1500)
        r = pg.goto(l, wait_until="domcontentloaded"); pg.wait_for_timeout(3000); print("   opens at:", r.status, pg.url[:160], "|", pg.title()[:80], "|", pg.evaluate("document.body.innerText.slice(0,140)").replace("\n", " "), flush=True)
    b.close()
