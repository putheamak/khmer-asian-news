"""Read-only: parts and heights of LinkedIn's official embed for several kinds of posts and widths."""
import re, urllib.request
from playwright.sync_api import sync_playwright
IDS = ["share:7531974757882155008", "activity:6991428791713632258", "activity:6917025560997085185", "activity:7003355358018609152", "ugcPost:6917025560997085185", "share:6917025560997085185"]
B = "https://www.linkedin.com/embed/feed/update/urn:li:"
for i in IDS[:]:
  try:
    r = urllib.request.urlopen(urllib.request.Request(B + i, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36", "Accept-Language": "en"}), timeout=20); h = r.read().decode("utf8", "replace")
    a = h[h.find("<article"):h.find("</article>")]; print("RAW", i, r.status, len(h), "ids:", re.findall(r'data-test-id="([^"]+)"', a), "imgs", len(re.findall(r"<img", a)), "video", "<video" in a, "iframe", "<iframe" in a)
  except Exception as e: print("RAW", i, e); IDS.remove(i)
for i in ("activity:1000000000000000001",):
    try: r = urllib.request.urlopen(urllib.request.Request(B + i, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0"}), timeout=20); h = r.read().decode(); print("GONE", r.status, "<article" in h, len(h))
    except Exception as e: print("GONE", e)
with sync_playwright() as p:
    b = p.chromium.launch()
    for i in IDS:
        for w in (300, 347, 400, 500):
            pg = b.new_page(viewport={"width": w, "height": 900}); pg.goto(B + i, wait_until="load"); pg.wait_for_timeout(2500)
            print("SIZE", i[-6:], w, pg.evaluate("""()=>{const a=document.querySelector('article');const k=[...a.children].map(e=>[e.tagName,(e.dataset.testId||e.className||'').slice(0,34),e.offsetHeight,Math.round(e.getBoundingClientRect().top)]).filter(x=>x[2]);const t=a.querySelector('[data-test-id$=commentary]');return JSON.stringify([a.offsetHeight,k,t&&[t.offsetHeight,t.scrollHeight,t.offsetWidth,getComputedStyle(t).lineHeight,getComputedStyle(t).fontFamily.slice(0,60),getComputedStyle(t).webkitLineClamp,t.textContent.length]])}"""), flush=True); pg.close()
    b.close()
