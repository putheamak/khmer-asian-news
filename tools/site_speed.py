"""Read-only speed check of the LIVE site, like a reader on a mid-range phone with 4G (throttled):
time to first post, bytes downloaded, requests, layout jumps (CLS) and how long the page froze (long tasks).
Run twice: first visit (empty cache) and a return visit. Prints JSON; saves shots/speed.json."""
import json, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else "https://putheamak.github.io/khmer-asian-news/"
OBS = """window.__cls=0;window.__long=0;window.__longN=0;window.__shifts=[];
const __name=n=>{if(!n||!n.closest)return String(n&&n.nodeName);const a=n.closest('article,.skel,.top,.feeds,#col,header,nav');return (n.nodeName+'.'+(n.className&&n.className.baseVal===undefined?String(n.className).split(' ')[0]:''))+' in '+(a?(a.nodeName+'.'+String(a.className).split(' ').slice(0,2).join('.')):'-')};
new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput){window.__cls+=e.value;window.__shifts.push({v:+e.value.toFixed(3),t:Math.round(e.startTime),src:(e.sources||[]).slice(0,3).map(x=>__name(x.node)+' '+Math.round(x.previousRect.y)+'→'+Math.round(x.currentRect.y))})}}).observe({type:'layout-shift',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries()){window.__long+=e.duration;window.__longN++}}).observe({type:'longtask',buffered:true});"""
res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="km-KH")
    for visit in ("first", "return", "no-scroll"):
        pg = ctx.new_page(); pg.add_init_script(OBS)
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1.6e6 / 8 * 1.0 * 5, "uploadThroughput": 750e3 / 8})
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        reqs = []; pg.on("requestfinished", lambda r: reqs.append(r))
        t0 = time.time()
        pg.goto(SITE, wait_until="commit")
        try:
            pg.wait_for_selector("article.post", timeout=30000); first_post = round(time.time() - t0, 2)
        except Exception:
            first_post = None
        pg.wait_for_timeout(8000)
        if visit != "no-scroll":
            for _ in range(12):                      # like a finger: 12 flicks of 250 px
                pg.mouse.wheel(0, 250); pg.wait_for_timeout(250)
        pg.wait_for_timeout(4000)
        fbx = pg.evaluate("()=>[...document.querySelectorAll('.fbx')].map(e=>({min:e.style.minHeight,h:e.offsetHeight,ifr:(e.querySelector('iframe')||{}).offsetHeight||0,y:Math.round(e.getBoundingClientRect().top+scrollY)}))")
        size = 0; kinds = {}
        for r in reqs:
            try:
                s = r.sizes(); n = s["responseBodySize"] + s["responseHeadersSize"]
            except Exception:
                n = 0
            size += max(n, 0)
            host = r.url.split("/")[2]; kinds[host] = kinds.get(host, 0) + max(n, 0)
        m = pg.evaluate("()=>({shifts:window.__shifts.sort((a,b)=>b.v-a.v).slice(0,6),cls:window.__cls,long:window.__long,longN:window.__longN,posts:document.querySelectorAll('article.post').length,dom:document.getElementsByTagName('*').length})")
        res.append({"visit": visit, "first_post_s": first_post, "requests": len(reqs), "kB": round(size / 1024),
                    "kB_by_host": {k: round(v / 1024) for k, v in sorted(kinds.items(), key=lambda x: -x[1])[:8]},
                    "layout_jumps_cls": round(m["cls"], 3), "frozen_ms": round(m["long"]), "freezes": m["longN"],
                    "posts_drawn": m["posts"], "page_elements": m["dom"], "biggest_jumps": m["shifts"], "facebook_boxes": fbx, "scrollY": pg.evaluate("Math.round(scrollY)")})
        pg.close()
    b.close()
print(json.dumps(res, indent=1))
Path("shots").mkdir(exist_ok=True); Path("shots/speed.json").write_text(json.dumps(res, indent=1))

# Speed budget (Mak, 10 Dec: "faster, consistently, for the future"). Over budget = the check fails, GitHub e-mails
# the owner, and the next session must fix it before new features. Change the numbers only with Mak's OK.
BUDGET = {"first": {"first_post_s": 2.0, "layout_jumps_cls": 0.1}, "return": {"first_post_s": 1.0, "layout_jumps_cls": 0.1}}
over = []
for r in res:
    for k, lim in BUDGET.get(r["visit"], {}).items():
        v = r.get(k)
        if v is None or v > lim:
            over.append(f'{r["visit"]} visit: {k} = {v} (budget {lim})')
print("SPEED BUDGET:", "OK" if not over else "OVER — " + "; ".join(over))
sys.exit(1 if over else 0)
