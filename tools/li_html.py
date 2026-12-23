"""Read-only: the raw page of LinkedIn's official embed (what a server can read) and its height at several widths and frame heights."""
import re, urllib.request
from playwright.sync_api import sync_playwright
U = "https://www.linkedin.com/embed/feed/update/urn:li:share:7531974757882155008"
for ua in ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36", "Mozilla/5.0"):
    try:
        r = urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": ua, "Accept-Language": "en"}), timeout=20); h = r.read().decode("utf8", "replace"); print("RAW", r.status, len(h))
        i = h.find("<article"); print("ART", re.sub(r"\s+", " ", h[i:i + 5200])); break
    except Exception as e: print("RAW fail", e)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (320, 350, 400, 500, 560):
        for H in (300, 1300):
            pg = b.new_page(viewport={"width": w, "height": H}); pg.goto(U, wait_until="load"); pg.wait_for_timeout(2500)
            print("SIZE", w, H, pg.evaluate("()=>[document.body.offsetHeight,document.documentElement.scrollHeight,[...document.images].slice(0,1).map(i=>[i.offsetWidth,i.offsetHeight,getComputedStyle(i).objectFit])]"), flush=True); pg.close()
    b.close()
