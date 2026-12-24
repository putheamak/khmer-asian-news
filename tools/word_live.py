"""Read-only: heading of the top-stories list on the live site, computer and phone."""
from pathlib import Path
from playwright.sync_api import sync_playwright
Path("shots").mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for W, H in ((1500, 900), (390, 844)):
        pg = b.new_context(viewport={"width": W, "height": H}, locale="km-KH").new_page(); pg.goto("https://taprom.com/?shot=1", wait_until="load"); pg.wait_for_timeout(6000)
        t = pg.evaluate("document.body.innerText"); print("WORD", W, "new:", "មាតិកាថ្មីៗថ្ងៃនេះ" in t, "old:", "ដំណឹងថ្មីៗពេញនិយម" in t, flush=True); pg.screenshot(path=f"shots/word-{W}.png")
    b.close()
