"""Read-only: the LinkedIn posts on the LIVE site: one word size, and the card ends where LinkedIn's post ends? Pictures in shots/."""
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True); bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(); r = b.new_context().request; ids = [x["id"] for x in r.get("https://taprom.com/api/feed").json()["posts"] if "linkedin.com" in (x.get("link") or "")]
    print("LIVE posts", ids, "| new version:", "one template" in r.get("https://taprom.com/").text().lower() or "1 template" in r.get("https://taprom.com/").text(), flush=True)
    for W, H in ((390, 1300), (820, 1500), (1536, 1400)):
        pg = b.new_context(viewport={"width": W, "height": H}, locale="km-KH").new_page(); Z = set()
        # a returning visitor: his browser still holds the old answers (25 Dec)
        pg.route(lambda u: "/api/li?url=" in u, lambda r: r.fulfill(json={"ok": True, "kind": "other", "words": [], "imgs": 0}))
        for i in ids:
            pg.goto(f"https://taprom.com/?shot=1#u{i}", wait_until="load"); pg.reload(); f = f"#ec-{i} iframe"
            try: pg.wait_for_selector(f, timeout=20000)
            except Exception: bad += 1; print("BAD no frame", W, i); continue
            pg.wait_for_timeout(5000); real = pg.query_selector(f).content_frame().evaluate("()=>{const a=document.querySelector('article');return a?a.getBoundingClientRect().height:0}")
            x = pg.evaluate("i=>{const f=document.querySelector('#ec-'+i+' iframe'),s=f.closest('.lis'),c=document.getElementById('ec-'+i);return {frame:f.offsetHeight,scale:s?s.style.transform.match(/scale\\((.*)\\)/)[1]:'old',card:c.offsetHeight,pic:!!c.querySelector('.lipic')}}", i)
            Z.add(x["scale"]); ok = abs(x["frame"] - real) <= 3; bad += not ok; print("LIVE", "OK " if ok else "BAD", W, i, x, "real", round(real), flush=True); pg.evaluate("document.querySelectorAll('#instMsg,.inst').forEach(e=>e.remove())")
            c = pg.query_selector(f"#ec-{i}"); c.scroll_into_view_if_needed(); c.screenshot(path=str(out / f"live-{i}-{W}.png"))
        ok = len(Z) == 1; bad += not ok; print("LIVE one size", ok, W, Z); pg.close()
    print("RESULT", bad, "bad"); b.close()
