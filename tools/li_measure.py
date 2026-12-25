"""Read-only: every LinkedIn post of the live feed as LinkedIn itself draws it, at many widths: real height of each part."""
import json, subprocess, re
from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path("shots"); out.mkdir(exist_ok=True)
EXTRA = ["https://www.linkedin.com/posts/international-partnerships-ugcPost-7540721173337276416-QfWc",
  "https://www.linkedin.com/posts/the-hope-effect_the-hope-effect-battambang-cambodia-announcement-activity-6991428791713632258--m9U",
  "https://www.linkedin.com/posts/nicole-luis-ab86b749_video-mara-uganda-sec-annual-event-2022-activity-7003355358018609152-FgXu"]
JS = """()=>{const a=document.querySelector('article');if(!a)return null;const R=e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]};
 const q=(s)=>[...a.querySelectorAll(s)].map(e=>[(e.getAttribute('data-test-id')||e.tagName).slice(-32),...R(e)]);
 const c=a.querySelector('[data-test-id*=commentary]'),cs=c&&getComputedStyle(c);
 const im=[...a.querySelectorAll('img,video,iframe')].filter(e=>e.getBoundingClientRect().height>90).map(e=>[e.tagName,...R(e),e.naturalWidth||e.videoWidth||0,e.naturalHeight||e.videoHeight||0,getComputedStyle(e).objectFit]);
 return {article:R(a),doc:document.documentElement.scrollHeight,font:cs&&cs.fontSize+'/'+cs.lineHeight,parts:q('[data-test-id]').filter(x=>x[4]>8),media:im,btn:[...a.querySelectorAll('a,button')].filter(e=>/^(like|comment|share)$/i.test(e.innerText.trim())).map(e=>[e.innerText.trim(),...R(e)])}}"""
def info(l):
    r = subprocess.run(["node", "--input-type=module", "-e", f"const m=await import('./server/src/index.js');console.log(await (await m.linkedinInfo({json.dumps(l)})).text());console.log(m.linkedinId({json.dumps(l)}).join(':'))"], capture_output=True, text=True, timeout=60)
    x = r.stdout.strip().split("\n"); return json.loads(x[0]), x[1]
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 540, "height": 1400})
    links = [x["link"] for x in ctx.request.get("https://taprom.com/api/feed").json()["posts"] if "linkedin.com" in (x.get("link") or "")]
    print("LIVE LINKS", len(links))
    for n, l in enumerate(list(dict.fromkeys(links + EXTRA))):
        try: d, urn = info(l)
        except Exception as e: print("SKIP", l, e); continue
        print("\n#####", n, l[:110], "|", {k: (v if k != "words" else [len(w) for w in v]) for k, v in d.items() if k != "img"}, flush=True)
        if d.get("gone"): continue
        pg = ctx.new_page(); pg.goto(f"https://www.linkedin.com/embed/feed/update/urn:li:{urn}", wait_until="load"); pg.wait_for_timeout(3500)
        (out / f"{n}.html").write_text(pg.content())
        for w in (320, 350, 370, 380, 390, 400, 420, 460, 500, 540, 600, 660):
            pg.set_viewport_size({"width": w, "height": 1400}); pg.wait_for_timeout(350); x = pg.evaluate(JS)
            if not x: print("no article"); break
            print(w, "H", x["article"], "doc", x["doc"], x["font"], "media", x["media"], "btn", x["btn"])
            if w in (350, 400, 540, 600): print("    ", x["parts"]); pg.screenshot(path=str(out / f"{n}-{w}.png"), full_page=True)
        pg.close()
    b.close()
