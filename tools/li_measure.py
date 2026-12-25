"""Read-only: many public LinkedIn posts as LinkedIn itself draws them, at the widths our card uses: height of each part → shots/m.json."""
import json, re, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
CO = ["unicef", "undp", "world-bank", "asian-development-bank", "fao", "canva", "ted-conferences", "national-geographic", "the-economist", "world-economic-forum", "care", "wwf"]
FIX = ["activity:6991428791713632258", "ugcPost:7540721173337276416", "activity:7003355358018609152"]
JS = """()=>{const a=document.querySelector('.main-feed-activity-card, article');if(!a)return null;const R=e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),+r.top.toFixed(1),Math.round(r.width),+r.height.toFixed(1)]};const c=a.querySelector('[data-test-id*=commentary]'),cs=c&&getComputedStyle(c);
 const A=document.querySelector('article');return {H:A.getBoundingClientRect().height,font:cs&&[cs.fontSize,cs.lineHeight,cs.fontFamily,cs.letterSpacing],bold:(e=>e&&getComputedStyle(e).fontWeight)(c&&c.querySelector('a')),parts:[...A.querySelectorAll('[data-test-id]')].map(e=>[e.getAttribute('data-test-id').slice(-30),...R(e)]).filter(x=>x[4]>4),
 media:[...A.querySelectorAll('img,video,iframe')].filter(e=>e.getBoundingClientRect().height>60).map(e=>[e.tagName,...R(e),e.naturalWidth||e.videoWidth||0,e.naturalHeight||e.videoHeight||0]),bar:R(A.querySelector('.social-action-bar')||A)}}"""
def info(u):
    r = subprocess.run(["node", "--input-type=module", "-e", f"const m=await import('./server/src/index.js');console.log(await (await m.linkedinInfo('https://www.linkedin.com/feed/update/urn:li:{u}')).text())"], capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout.strip() or "{}")
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 600, "height": 1400}, locale="en-US")
    ids = []
    for x in ctx.request.get("https://taprom.com/api/feed").json()["posts"]:
        m = re.search(r"linkedin\.com/posts/\S*?[-_](activity|share|ugcPost)-(\d+)", x.get("link") or "")
        if m: ids.append(m[1] + ":" + m[2])
    ids += FIX
    for c in CO:
        try: h = ctx.request.get(f"https://www.linkedin.com/company/{c}/", timeout=20000); t = h.text()
        except Exception as e: print(c, repr(e)[:80]); continue
        f = list(dict.fromkeys(re.findall(r"urn:li:((?:activity|ugcPost|share):\d{15,22})", t))); print(c, h.status, len(f), flush=True); ids += f[:6]
    res = []
    for u in list(dict.fromkeys(ids))[:60]:
        try:
            d = info(u)
            if not d.get("ok"): print("no", u, d.get("code")); continue
            pg = ctx.new_page(); pg.goto(f"https://www.linkedin.com/embed/feed/update/urn:li:{u}", wait_until="load", timeout=30000); pg.wait_for_timeout(2000); M = {}
            for w in (370, 392, 440, 520, 600, 660): pg.set_viewport_size({"width": w, "height": 1400}); pg.wait_for_timeout(250); M[w] = pg.evaluate(JS)
            pg.set_viewport_size({"width": 600, "height": 1400}); pg.screenshot(path=str(out / (u.replace(":", "-") + ".jpg")), type="jpeg", quality=45, full_page=True); pg.close()
            res.append({"u": u, "d": d, "m": M}); print(u, d["kind"], d.get("inner"), d["imgs"], d.get("ratio"), flush=True)
        except Exception as e: print("ERR", u, repr(e)[:120])
    (out / "m.json").write_text(json.dumps(res)); b.close()
