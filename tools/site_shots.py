"""Read-only: open the LIVE website like a reader on several screen sizes (small phone → computer), scroll to the
reader posts with Facebook/YouTube on "ថ្មីបំផុត", take screenshots and measure whether each embed fits the screen
(not cut off) and is centred. Saves to shots/ (report.json + PNGs)."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else "https://taprom.com/"
# Screen density stays 1: headless Chromium draws Facebook's iframe at 1/density on emulated 2x/3x screens
# (seen 6 Dec even where the site shrinks nothing); real phones are not affected.
# (name, width, height, mobile, density, colour mode, browser): "forcedark" = the browser darkens pages itself,
# like Vivo / Samsung night mode (Chrome's force-dark switch)
SIZES = [("phone320", 320, 700, True, 1, "light", "std"), ("phone360-dark", 360, 780, True, 1, "dark", "std"),
         ("phone360-vivo-night", 360, 780, True, 1, "dark", "forcedark"), ("phone412", 412, 915, True, 1, "light", "std"),
         ("tablet768", 768, 1024, True, 1, "light", "std"), ("desktop", 1366, 900, False, 1, "light", "std")]
import os
if os.environ.get("ONLY"):                          # e.g. ONLY=phone412,desktop MAX=8 for a quick check
    SIZES = [x for x in SIZES if x[0] in os.environ["ONLY"].split(",")]
MAX = int(os.environ.get("MAX", "3"))
out = Path("shots"); out.mkdir(exist_ok=True)
report = []
with sync_playwright() as p:
    browsers = {"std": p.chromium.launch(),
                "forcedark": p.chromium.launch(args=["--enable-features=WebContentsForceDark:inversion_method/cielab_based"])}
    for tag, w, h, mob, dpr, scheme, br in SIZES:
        ctx = browsers[br].new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob, locale="km-KH",
                                       device_scale_factor=dpr, color_scheme=scheme)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(SITE + "?shot=1", wait_until="networkidle"); pg.wait_for_timeout(2500)
        pg.locator("[data-feed=latest]").first.click(); pg.wait_for_timeout(1500)
        for _ in range(6):                              # let the 15-at-a-time feed add more posts
            pg.evaluate("scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(700)
        pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(500)
        cards = pg.locator(".ecard"); n = cards.count(); done = 0
        for i in range(n):
            c = cards.nth(i)
            if done >= MAX:
                break
            c.scroll_into_view_if_needed(); pg.wait_for_timeout(1500)
            if not c.locator(".fbx, .ytl, .bskx").count():
                continue
            pg.evaluate("el => window.scrollBy(0, el.getBoundingClientRect().top - 110)", c.element_handle())
            pg.wait_for_timeout(15000)
            fr = c.locator("iframe").first
            bb = fr.bounding_box() if fr.count() else None
            card = c.bounding_box()
            r = {"view": tag, "card": i, "frame": [round(bb["x"]), round(bb["width"]), round(bb["height"])] if bb else None}
            if bb:
                r["fits_screen"] = bb["x"] >= -1 and bb["x"] + bb["width"] <= w + 1
                r["fits_card"] = bb["x"] >= card["x"] - 1 and bb["x"] + bb["width"] <= card["x"] + card["width"] + 1
                r["centre_offset_px"] = round((bb["x"] + bb["width"] / 2) - (card["x"] + card["width"] / 2))
                box = c.locator(".fbx, .ytl, .bskx").first.bounding_box()
                r["box_h"] = round(box["height"])
                r["nothing_hidden"] = bb["y"] + bb["height"] <= box["y"] + box["height"] + 2 and box["height"] > 150
            report.append(r)
            pg.screenshot(path=str(out / f"{tag}-{i}.png"))
            done += 1
        if tag in ("desktop", "phone412"):              # Sport feed: Bang Sport Daily briefs + their photos
            pg.evaluate("scrollTo(0,0)"); pg.locator("[data-view=feeds]:visible").first.click(); pg.wait_for_timeout(600)
            pg.locator("button[data-topic=sport]").first.click(); pg.wait_for_timeout(4000)
            bsd = pg.locator("article.post:has(.bsdlink)")
            imgs = pg.evaluate("()=>[...document.querySelectorAll('article.post:has(.bsdlink) img')].map(i=>i.naturalWidth)")
            report.append({"view": tag, "sport_feed_bsd_posts": bsd.count(), "bsd_photo_widths": imgs,
                           "sport_count_label": pg.locator("#feedList [data-topic=sport] small").first.inner_text() if pg.locator("#feedList [data-topic=sport] small").count() else None})
            if bsd.count():
                bsd.first.scroll_into_view_if_needed(); pg.wait_for_timeout(1500); pg.screenshot(path=str(out / f"{tag}-sport.png"))
        report.append({"view": tag, "errors": errs})
        ctx.close()
    # ⛶ full screen on real video posts (13 Dec 23:40: the player was invisible — check it is SEEN). ONLY=fullscreen
    if not os.environ.get("ONLY") or "fullscreen" in os.environ["ONLY"]:
        for tag, w, h, mob in [("phone412", 412, 915, True), ("desktop", 1366, 900, False)]:
            ctx = browsers["std"].new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob, locale="km-KH")
            pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            # phone: in-page full screen (as on iPhone), because a browser in real full screen cannot be turned sideways here
            if mob: pg.add_init_script("Element.prototype.requestFullscreen=undefined;Element.prototype.webkitRequestFullscreen=undefined")
            pg.goto(SITE + "?shot=1", wait_until="load"); pg.wait_for_timeout(6000)
            n = min(pg.locator(".efs").count(), 3)
            for i in range(n):
                try:
                    b = pg.locator(".efs").nth(i); b.scroll_into_view_if_needed(); b.click(); pg.wait_for_timeout(6000)
                    m = pg.evaluate("""()=>{const b=document.querySelector('.fbx.vfs');const f=b?b.querySelector('iframe'):document.querySelector('#vxfr iframe');if(!f)return null;const r=f.getBoundingClientRect();
                      return {same_player:!!b,w:Math.round(r.width),h:Math.round(r.height),on_top:document.elementFromPoint(innerWidth/2,innerHeight/2)===f,app:f.title||'facebook'}}""")
                    if m: m["screen_used_pct"] = round(100 * m["w"] * m["h"] / (w * h))
                    # 14 Dec: turning the phone sideways must keep the SAME player (a resize used to re-draw it: video
                    # stopped, ‹ gone). Mark the frame, rotate (phone) / grow (computer), check it is still the same one.
                    if m and m.get("same_player") and mob:
                        pg.evaluate("()=>{const f=document.querySelector('.fbx.vfs iframe');if(f)f.dataset.mark='orig'}")
                        try:
                            pg.set_viewport_size({"width": h, "height": w}); pg.wait_for_timeout(1500)
                            m["after_turn"] = pg.evaluate("""()=>{const b=document.querySelector('.fbx.vfs'),f=b&&b.querySelector('iframe');
                              return {still_full:!!b,same_frame:!!(f&&f.dataset.mark==='orig'),back_button:!!(b&&b.querySelector('.vfsx'))}}""")
                            pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(800)
                        except Exception as e:
                            m["after_turn"] = {"failed": str(e)[:120]}
                    report.append({"view": "fullscreen-" + tag, "post": i, "player": m, "errors": errs})
                    pg.screenshot(path=str(out / f"fullscreen-{tag}-{i}.png"))
                    pg.go_back(); pg.wait_for_timeout(800)
                except Exception as e:
                    report.append({"view": "fullscreen-" + tag, "post": i, "failed": str(e)[:200]})
            ctx.close()
    # Bayon full-screen player (13 Dec): one Short and one documentary on phone portrait/landscape, tablet, computer.
    # ONLY=bayon runs just this part.
    import urllib.request
    by = json.loads(urllib.request.urlopen(urllib.request.Request(SITE + "bayon.json", headers={"User-Agent": "Mozilla/5.0 KhmerAsianNews-SiteCheck"})).read()).get("videos", [])   # Cloudflare refuses "Python-urllib"
    picks = [v for v in [next((v for v in by if v.get("short") and v.get("tier") == "A"), None),
                         next((v for v in by if not v.get("short") and v.get("tier") == "A"), None)] if v]
    if not os.environ.get("ONLY") or "bayon" in os.environ["ONLY"]:
        for tag, w, h, mob in [("phone412", 412, 915, True), ("phone-landscape", 915, 412, True), ("tablet820", 820, 1180, True),
                               ("tablet-landscape", 1180, 820, True), ("desktop", 1366, 900, False)]:
            for v in picks:
                kind = "short" if v.get("short") else "doc"
                ctx = browsers["std"].new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob, locale="km-KH")
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
                pg.goto(SITE + "?shot=1#by-" + v["id"], wait_until="load")
                try:
                    pg.wait_for_selector("#byx iframe", timeout=20000); pg.wait_for_timeout(8000)
                    fr = pg.locator("#byx .byxsl[data-i='0'] iframe").bounding_box()
                    acts = pg.locator("#byx .byxsl[data-i='0'] .acts").bounding_box()
                    report.append({"view": "bayon-" + tag, "kind": kind, "video": [round(fr["width"]), round(fr["height"])],
                                   "screen_used_pct": round(100 * fr["width"] * fr["height"] / (w * h)),
                                   "buttons_on_screen": acts["y"] + acts["height"] <= h + 1 and acts["x"] + acts["width"] <= w + 1,
                                   "buttons": pg.locator("#byx .byxsl[data-i='0'] .act").count(), "errors": errs})
                except Exception as e:
                    report.append({"view": "bayon-" + tag, "kind": kind, "failed": str(e)[:200], "errors": errs})
                pg.screenshot(path=str(out / f"bayon-{tag}-{kind}.png")); ctx.close()
    # Trips «ផែនការដំណើរ» (14 Dec): 🔍 → "Plan a trip" → route list → first route (map + places). ONLY=trips
    if not os.environ.get("ONLY") or "trips" in os.environ["ONLY"]:
        for tag, w, h, mob in [("phone412", 412, 915, True), ("desktop", 1366, 900, False)]:
            ctx = browsers["std"].new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob, locale="km-KH")
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(SITE + "?shot=1", wait_until="load"); pg.wait_for_timeout(4000)
            try:
                pg.click(".top [data-a=srch]"); pg.wait_for_timeout(600)
                pg.screenshot(path=str(out / f"trips-{tag}-search.png"))
                pg.click("[data-a=smtrip] >> visible=true"); pg.wait_for_selector(".trcard", timeout=15000); pg.wait_for_timeout(800)
                cards = pg.locator(".trcard").count(); pg.screenshot(path=str(out / f"trips-{tag}-list.png"))
                pg.locator(".trcard").nth(1 if cards > 1 else 0).click()
                pg.wait_for_selector(".trgdir", timeout=15000); pg.wait_for_timeout(5000)
                dots = pg.locator("#trmap path.leaflet-interactive").count()
                filt = pg.locator("#trmap .trfilt [data-trf]").count()
                pg.screenshot(path=str(out / f"trips-{tag}-route.png"))
                pop = None
                try:   # tap a place dot (not the road line) and read the pop-up
                    for i in range(dots - 1, 0, -1):
                        pg.locator("#trmap path.leaflet-interactive").nth(i).click(force=True); pg.wait_for_timeout(600)
                        if pg.locator(".trpop").count():
                            pop = {"name": pg.locator(".trpop b").first.text_content(), "google": "google.com/maps" in (pg.locator(".trpop .trpg").get_attribute("href") or "")}
                            pg.screenshot(path=str(out / f"trips-{tag}-popup.png")); break
                except Exception as e:
                    pop = {"failed": str(e)[:120]}
                report.append({"view": "trips-" + tag, "routes": cards, "list_under_map": pg.locator(".trp").count(), "dots_on_map": dots, "filter_buttons": filt, "popup": pop,
                               "map_tiles": pg.locator("#trmap img.leaflet-tile").count(), "map_buttons": pg.locator(".trctl [data-trc]").count(),
                               "road": pg.locator(".trroadb").first.text_content() if pg.locator(".trroadb").count() else None,
                               "chips_wrap": pg.evaluate("(document.querySelector('.trchips')&&getComputedStyle(document.querySelector('.trchips')).flexWrap)||null"),
                               "errors": errs})
                pg.screenshot(path=str(out / f"trips-{tag}-route.png"))
            except Exception as e:
                report.append({"view": "trips-" + tag, "failed": str(e)[:200], "errors": errs})
                pg.screenshot(path=str(out / f"trips-{tag}-failed.png"))
            ctx.close()
    # Taprom (15 Dec): the old address and www. must land on the same page at https://taprom.com
    if not os.environ.get("ONLY") or "taprom" in os.environ["ONLY"] or "trips" in os.environ["ONLY"]:
        ctx = browsers["std"].new_context(viewport={"width": 412, "height": 915}, is_mobile=True)
        res = {}
        for src in ("https://putheamak.github.io/khmer-asian-news/about.html", "https://www.taprom.com/policy.html", "https://taprom.com/"):
            pg = ctx.new_page()                       # its own tab: an error page must not disturb the next address
            try:
                pg.goto(src, wait_until="load"); pg.wait_for_timeout(2500)
                res[src] = {"landed": pg.url, "posts": pg.locator("article.post").count() if pg.url.rstrip("/").endswith("taprom.com") else None}
            except Exception as e:
                res[src] = {"failed": str(e)[:120]}
        report.append({"view": "taprom-addresses", **res}); ctx.close()
    for x in browsers.values():
        x.close()
print(json.dumps(report, ensure_ascii=False, indent=1))
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
