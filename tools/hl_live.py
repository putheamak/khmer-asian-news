"""28 Dec 2026 (Mak): on the LIVE site as a visitor sees it: yellow search words, song ranks, no course lesson in Life skills. Read only."""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
C = {x["id"] for c in json.loads(Path("docs/bayon-courses.json").read_text(encoding="utf-8"))["courses"] for x in c["lessons"]}
Path("shots").mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((390, 844), (1366, 900)):
        g = b.new_page(viewport={"width": w, "height": h}); g.goto(f"https://taprom.com/?x={int(time.time())}"); g.wait_for_timeout(5000)
        g.evaluate("()=>{const q=document.getElementById('q');q.value='កម្ពុជា';q.dispatchEvent(new Event('input',{bubbles:true}))}"); g.wait_for_timeout(1500)
        print("LIVE", w, "yellow words:", g.evaluate("(CSS.highlights.get('found')||{size:0}).size")); g.screenshot(path=f"shots/hl-{w}.png")
        g.evaluate("()=>{const q=document.getElementById('q');q.value='';q.dispatchEvent(new Event('input',{bubbles:true}))}")
        g.evaluate("document.querySelector('[data-view=bayon]').click()"); g.wait_for_timeout(5000)
        if g.locator("[data-a=bylf][data-k=songs]").count():
            g.evaluate("document.querySelector('[data-a=bylf][data-k=songs]').click()"); g.wait_for_timeout(1500); r = g.locator(".rkno").all_inner_texts(); print("LIVE", w, "songs", len(r), r[:1], r[-1:]); g.screenshot(path=f"shots/songs-{w}.png")
            print("LIVE last song:", g.locator(".byc").last.inner_text().replace("\n", " | ")[:200])
        g.evaluate("document.querySelector('[data-a=bylf][data-k=skills]').click()"); g.wait_for_timeout(1500)
        ids = set(g.evaluate("[...document.querySelectorAll('.byc')].map(x=>x.dataset.vid)")); print("LIVE", w, "life skills:", len(ids), "| also a lesson in a course:", len(ids & C)); g.close()
