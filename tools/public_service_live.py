"""27 Dec: the LIVE Bayon tab «សេវាសាធារណៈ» in a real browser: number of videos, YouTube's pictures, and for every video whether YouTube's player accepts it. Reads only."""
import json, re, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
S = "https://taprom.com/"; Path("shots").mkdir(exist_ok=True)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
T = json.load(get(S + "radar-new.json"))["stories"] + json.load(get(S + "radar-old.json"))["stories"]   # 27 Dec 15:25: ASEAN has 11 members
_x = lambda pat: sum(bool(re.search(pat, (s.get("brief_en") or "") + (s.get("brief_km") or ""), re.I)) for s in T)
print("LIVE stories", len(T), "| ASEAN 11:", _x(r"ASEAN is [^.]*\b(11|eleven)\b"), _x("អាស៊ាន គឺជា[^។]*១១ នៅ"), "| ASEAN 10:", _x(r"ASEAN is [^.]*\b(10|ten)\b"), _x("អាស៊ាន គឺជា[^។]*១០ នៅ"))
_h = json.load(get(S + "ask-health.json"))["F"]; print("LIVE health places", len(_h), "| spelling", any("គន្ធបុប្ផា" in f.get("km", "") for f in _h))   # 28 Dec: Ask reads this file
V = [v for g in json.load(get(S + "bayon-public.json"))["groups"] for v in g["videos"]]; print("LIVE list", len(V), "videos")
for v in V:
    try: ok = get("https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + v["id"]).status == 200
    except Exception as e: ok = str(e)
    if ok is not True: print("LIVE BAD", v["id"], ok)
h = get(S + "s/by-" + V[0]["id"]); print("LIVE share page", h.status)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, hh in (("phone", 412, 915), ("computer", 1366, 900)):
        pg = b.new_context(viewport={"width": w, "height": hh}, is_mobile=w < 500, has_touch=w < 500, locale="km-KH").new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.goto(S + "?shot=1", wait_until="load"); pg.wait_for_timeout(5000)
        pg.evaluate("document.querySelector('[data-view=bayon]').click()"); pg.wait_for_timeout(3000); pg.locator("[data-a=byps]").click(); pg.wait_for_timeout(4000)
        print("LIVE", name, "cards", pg.locator(".byg .byc").count(), "pictures", pg.evaluate("[...document.querySelectorAll('.byg img')].filter(i=>i.complete&&i.naturalWidth>120).length"), "errors", errs); pg.screenshot(path=f"shots/public-{name}.png")
        for sel, nm in (("[data-a=bylf][data-k=skills]", "life"), ("[data-a=bylf][data-k=songs]", "songs"), ("[data-a=bycr]", "courses")):               # 27 Dec 14:50: as a reader sees them
            pg.locator(sel).click(); pg.wait_for_timeout(3500); heads = [h.replace("\n", " ") for h in pg.locator(".skh").all_inner_texts()]
            print("LIVE", name, nm, "cards", pg.locator(".byc").count(), heads, "review buttons", pg.locator("[data-a=byset]").count(), "errors", errs); pg.screenshot(path=f"shots/{nm}-{name}.png")
        ab = pg.context.new_page()
        for doc in ("about", "policy", "privacy"):                                # 27 Dec 21:37: readers must see the address (Cloudflare hides it from robots)
            ab.goto(f"{S}{doc}.html", wait_until="load"); ab.wait_for_timeout(1500)
            print("LIVE", name, "MAIL", doc, ab.evaluate("[...document.querySelectorAll('main a')].filter(a=>/hello@/.test(a.textContent+a.href)||/protect/.test(a.textContent+a.href)).map(a=>a.textContent+' -> '+a.href)"))
        ab.close()
        print("LIVE", name, "tabs", pg.evaluate("[...document.querySelectorAll('[data-a=bylf],[data-a=bysk]')].map(x=>x.dataset.k||'SKILLS')")); pg.locator("[data-a=byps]").click(); pg.wait_for_timeout(1500)
        pg.locator("[data-a=byopen]").first.click(); pg.wait_for_timeout(8000); pg.screenshot(path=f"shots/public-{name}-player.png")
    g = json.load(get("https://khmerasian-api.putheamak.workers.dev/api/health")); print("LIVE server", g)
