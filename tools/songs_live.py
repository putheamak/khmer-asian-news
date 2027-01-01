"""Read only: song story, song page and "Play all" on the LIVE site, computer and phone (workflow "Facebook box probe", video = songs-live).
YouTube shows GitHub's computers "confirm you're not a bot": the sound cannot be proved here."""
import os, sys
from playwright.sync_api import sync_playwright
KEY = os.environ.get("STORY") or "song-vannda-round1-20270101"
os.makedirs("shots", exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in (("computer", 1366, 768), ("phone", 390, 844)):
        pg = b.new_page(viewport={"width": w, "height": h}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto("https://taprom.com/?x=2#r" + KEY); pg.wait_for_timeout(9000); pg.screenshot(path=f"shots/song-story-{name}.png")
        print("SONGS", name, "story button:", pg.inner_text("[data-sggo]").replace("\n", " | "), "| edited by the editor:", pg.locator(".ailbl.ed").count())
        pg.click("[data-sggo]"); pg.wait_for_timeout(6000); pg.screenshot(path=f"shots/song-page-{name}.png")
        print("SONGS", name, "page:", pg.evaluate("[...document.querySelectorAll('.lfc')].map(c=>((c.querySelector('.rkno')||{}).textContent||'-')+' '+c.querySelector('.byt').textContent.slice(0,16))")[:10])
        print("SONGS", name, "note:", pg.evaluate("document.querySelector('.sgall').nextElementSibling.textContent"))
        pg.click("[data-song=all]"); pg.wait_for_timeout(1500); pg.screenshot(path=f"shots/song-all-{name}.png"); print("SONGS", name, "play all opens the player:", pg.locator("#mus iframe").count(), pg.locator("#mus").is_visible(), "errors", errs)
    b.close()
