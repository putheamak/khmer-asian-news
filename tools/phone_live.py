"""28 Dec 2026 (Mak: "the mobile app is broken"): the LIVE site in the engines of iPhone (WebKit) and Android (Chromium), as a visitor and with an editor's
screens (the sign-in answer is made up inside the test browser only). Three openings each, because the app keeps a copy of the page. Read only."""
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
Path("shots").mkdir(exist_ok=True)
S = "https://taprom.com/"
import urllib.request
for u in ("hl.js?v=1", "no-such-file-xyz.js"):
    try:
        r = urllib.request.urlopen(urllib.request.Request(S + u, headers={"User-Agent": "Mozilla/5.0 KhmerAsianNews-SiteCheck"})); print("LIVE file", u, r.status, r.headers.get("content-type"), "| cache:", r.headers.get("cache-control"))
    except Exception as x: print("LIVE file", u, str(x)[:80])
with sync_playwright() as p:
    for eng, dev in (("webkit", "iPhone 13"), ("webkit", "iPhone SE"), ("chromium", "Pixel 7"), ("chromium", "Galaxy S9+")):
        b = getattr(p, eng).launch()
        for ed in (False, True):
            cx = b.new_context(**{k: v for k, v in p.devices[dev].items() if k != "default_browser_type"}); cx.route("**/hl.js*", lambda r: r.abort()); g = cx.new_page(); errs = []   # the file that broke phones: the app must open without it
            g.on("pageerror", lambda e: errs.append(str(e)[:220]))
            g.on("console", lambda m: m.type == "error" and errs.append("console " + m.text[:200]))
            g.on("requestfailed", lambda r: "taprom.com" in r.url and errs.append(f"failed {r.url[:90]} {r.failure}"))
            if ed:
                g.add_init_script("try{localStorage.setItem('kan_session','test')}catch(e){}")
                cx.route("**/api/me", lambda r: r.fulfill(json={"user": {"id": 1, "name": "Test", "editor": True, "username": "test"}}))
            tag = f"LIVE {eng} {dev}{' editor' if ed else ''}"
            for n in range(3):
                try: g.goto(S, timeout=40000)
                except Exception as x: print(tag, "open failed", str(x)[:150]); continue
                g.wait_for_timeout(5000)
                print(tag, n, "posts", g.locator("#col .post").count(), "buttons", g.locator("#bottom .ni").count(), "HL", g.evaluate("typeof HL"), "wide", g.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
            if g.locator("#nybox").count():      # New Year scene, until 3 Jan 2027
                print(tag, "NEWYEAR", g.inner_text("#nybox").replace("\n", " "))
                for n in ("fire", "wish", "lotus"): g.locator(f"#nybox [data-n={n}]").tap(timeout=5000)   # the install message must not cover them
                g.wait_for_timeout(900)
            t = f"{dev.replace(' ', '')}{'-ed' if ed else ''}"
            g.screenshot(path=f"shots/{t}-home.png")
            for v in ("talk", "watch", "bayon"):
                try:
                    g.locator(f"#bottom [data-view={v}]").tap(timeout=5000); g.wait_for_timeout(2500); print(tag, "tap", v, "ok", len(g.inner_text("#col")))
                    g.screenshot(path=f"shots/{t}-{v}.png")
                except Exception as x: print(tag, "tap", v, "FAILED", str(x)[:300].replace("\n", " "))
            print(tag, "errors:", list(dict.fromkeys(errs))[:8]); cx.close()
        b.close()
