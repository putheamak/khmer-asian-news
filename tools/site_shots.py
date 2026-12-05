"""Read-only: open the LIVE website like a reader (phone + computer), scroll to the reader posts on the
"ថ្មីបំផុត" tab and take screenshots, so embeds (Facebook, YouTube…) can be checked for real. Saves to shots/."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else "https://putheamak.github.io/khmer-asian-news/"
out = Path("shots"); out.mkdir(exist_ok=True)
report = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for tag, vp, mob in [("phone", {"width": 412, "height": 915}, True), ("desktop", {"width": 1366, "height": 900}, False)]:
        ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, locale="km-KH")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(SITE + "?shot=1", wait_until="networkidle"); pg.wait_for_timeout(2500)
        pg.locator("[data-feed=latest]").first.click(); pg.wait_for_timeout(1500)
        cards = pg.locator(".ecard"); n = cards.count()
        for i in range(min(n, 8)):
            c = cards.nth(i); c.scroll_into_view_if_needed(); pg.wait_for_timeout(1500)
            pg.evaluate("el => window.scrollBy(0, el.getBoundingClientRect().top - 110)", c.element_handle())
            pg.wait_for_timeout(9000)
            fr = c.locator("iframe").first
            size = fr.bounding_box() if fr.count() else None
            report.append({"view": tag, "card": i, "frames": c.locator("iframe").count(),
                           "frame_size": [round(size["width"]), round(size["height"])] if size else None,
                           "text": c.inner_text()[:80].replace("\n", " ")})
            pg.screenshot(path=str(out / f"{tag}-{i}.png"))                # what a reader sees on the screen
            if c.locator("iframe").count():                                    # and further down the same card
                pg.mouse.wheel(0, vp["height"] - 200); pg.wait_for_timeout(4000)
                pg.screenshot(path=str(out / f"{tag}-{i}b.png"))
        report.append({"view": tag, "errors": errs})
        ctx.close()
    b.close()
print(json.dumps(report, ensure_ascii=False, indent=1))
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
