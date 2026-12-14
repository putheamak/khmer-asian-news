import sys, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
DOCS=sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",8768),functools.partial(Q,directory=DOCS));threading.Thread(target=srv.serve_forever,daemon=True).start()
full=json.load(open(DOCS+"/radar.json"))["stories"]
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={"width":412,"height":915});errs=[];pg.on("pageerror",lambda e:errs.append(str(e)[:200]))
    got=[]
    pg.on("request",lambda r:got.append(r.url.split("/")[-1]) if "radar" in r.url else None)
    pg.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.goto("http://127.0.0.1:8768/index.html",wait_until="load");pg.wait_for_timeout(3000)
    print("at start loaded:",got)
    for feed in ("latest","foryou"):
        pg.evaluate(f"()=>{{document.querySelector('[data-feed={feed}]').click();scrollTo(0,0)}}");pg.wait_for_timeout(500)
        for i in range(80):
            pg.evaluate("scrollTo(0,document.body.scrollHeight)");pg.wait_for_timeout(250)
            if not pg.evaluate("!!document.getElementById('more')"):break
        ids=pg.evaluate("[...document.querySelectorAll('#col article[data-open^=r]')].map(a=>a.dataset.open)")
        print(feed,"radar stories shown",len(ids),"dupes",len(ids)-len(set(ids)),"of",len(full),"| files:",got)
    pg.evaluate("()=>document.querySelector('#bottom [data-view=talk],#navItems [data-view=talk]').click()");pg.wait_for_timeout(1500)
    print("talk view first page ok:",pg.evaluate("document.querySelectorAll('#col article').length"))
    print("errors",errs);b.close()
srv.shutdown()
