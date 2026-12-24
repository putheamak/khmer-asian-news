"""Read-only (24 Dec 21:54): the LIVE site — how fast and calm an offer opens (first visit, then with the device's copy), and the install message."""
from pathlib import Path
from playwright.sync_api import sync_playwright
Path("shots").mkdir(exist_ok=True)
D = "window.J=[];document.addEventListener('DOMContentLoaded',()=>{const f=()=>{const e=document.querySelector('#list .card.hit');J.push([Math.round(performance.now()),e?Math.round(e.getBoundingClientRect().top):null]);if(performance.now()<8000)requestAnimationFrame(f)};f()})"
with sync_playwright() as p:
    b = p.chromium.launch(); q = b.new_context().request; d = q.get("https://taprom.com/api/deals").json(); print("SETTING", d["min_order"], [(x["id"], x["title"], x["min_qty"]) for x in d["deals"]], flush=True); i = d["deals"][-1]["id"]
    for W, H in ((390, 844), (1500, 900)):
        c = b.new_context(viewport={"width": W, "height": H}, locale="km-KH"); c.add_init_script(D)
        for n in (1, 2):
            g = c.new_page(); g.goto(f"https://taprom.com/deals/?shot=1#d{i}"); g.wait_for_timeout(8500); J = [x for x in g.evaluate("J") if x[1] is not None]
            r = g.evaluate("(()=>{const e=document.querySelector('.card.hit .ph').getBoundingClientRect(),h=document.querySelector('header').getBoundingClientRect();return e.top>=h.bottom-1&&e.bottom<=innerHeight})()")
            print("OPEN", W, "visit", n, "| card shown after", J[0][0], "ms | positions", sorted({x[1] for x in J}), "| photo whole", r, "|", g.url[-12:], flush=True); g.screenshot(path=f"shots/open{W}-{n}.png"); g.close()
        c.close()
    c = b.new_context(viewport={"width": 390, "height": 844}, locale="km-KH", user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
    for u in ("/", "/deals/"):
        g = c.new_page(); g.goto("https://taprom.com" + u); g.wait_for_timeout(7000); print("INSTALL", u, g.locator(".insb").count(), g.locator(".insb").inner_text()[:120].replace("\n", " | ") if g.locator(".insb").count() else ""); g.screenshot(path=f"shots/inst{len(u)}.png")
    b.close()
