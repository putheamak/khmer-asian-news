"""Where does the time before the first post go? Local, 4x slower CPU, 150 ms latency (like the live check)."""
import sys, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8767), functools.partial(Q, directory=DOCS))
threading.Thread(target=srv.serve_forever, daemon=True).start()
INIT = """window.__T={};new MutationObserver((m,o)=>{if(!__T.post&&document.querySelector('article.post')){__T.post=performance.now();}}).observe(document,{subtree:true,childList:true});
new PerformanceObserver(l=>{(__T.lt=__T.lt||[]).push(...l.getEntries().map(e=>[Math.round(e.startTime),Math.round(e.duration)]))}).observe({type:'longtask',buffered:true});"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for visit in ("first", "return"):
        ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True) if visit == "first" else ctx
        pg = ctx.new_page(); pg.add_init_script(INIT)
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 1e6, "uploadThroughput": 9e4})
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        pg.goto("http://127.0.0.1:8767/index.html", wait_until="load"); pg.wait_for_timeout(4000)
        r = pg.evaluate("""()=>({post:Math.round(__T.post),lt:__T.lt,res:performance.getEntriesByType('resource').filter(e=>/json|\\.js/.test(e.name)).map(e=>[e.name.split('/').pop().slice(0,30),Math.round(e.startTime),Math.round(e.responseEnd),Math.round(e.transferSize/1024)]),
          nav:(e=>({resp:Math.round(e.responseEnd),dcl:Math.round(e.domContentLoadedEventEnd),kB:Math.round(e.transferSize/1024)}))(performance.getEntriesByType('navigation')[0])})""")
        print(visit, json.dumps(r))
        if visit == "first": pg.close()
    b.close()
srv.shutdown()
