import sys, threading, http.server, functools, json, collections
from playwright.sync_api import sync_playwright
DOCS=sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",8769),functools.partial(Q,directory=DOCS));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={"width":412,"height":915},is_mobile=True)
    pg=ctx.new_page();pg.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.goto("http://127.0.0.1:8769/index.html");pg.wait_for_timeout(3000)
    pg2=ctx.new_page();pg2.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    c=ctx.new_cdp_session(pg2);c.send("Emulation.setCPUThrottlingRate",{"rate":4});c.send("Profiler.enable");c.send("Profiler.setSamplingInterval",{"interval":200});c.send("Profiler.start")
    pg2.goto("http://127.0.0.1:8769/index.html");pg2.wait_for_selector("article.post");prof=c.send("Profiler.stop")["profile"]
    nodes={n["id"]:n for n in prof["nodes"]};self_t=collections.Counter()
    dt=prof["timeDeltas"]
    for s,d in zip(prof["samples"],dt):
        n=nodes[s];f=n["callFrame"];self_t[(f["functionName"] or "(anon)")+":"+str(f["lineNumber"]+1)]+=d
    # inclusive per function
    parent={};[parent.__setitem__(ch,n["id"]) for n in prof["nodes"] for ch in n.get("children",[])]
    inc=collections.Counter()
    for s,d in zip(prof["samples"],dt):
        seen=set();x=s
        while x in nodes:
            f=nodes[x]["callFrame"];k=(f["functionName"] or "(anon)")+":"+str(f["lineNumber"]+1)
            if k not in seen:inc[k]+=d;seen.add(k)
            x=parent.get(x)
    print("self ms",[(k,round(v/1000)) for k,v in self_t.most_common(12)])
    print("incl ms",[(k,round(v/1000)) for k,v in inc.most_common(25) if not k.startswith("(")])
    b.close()
srv.shutdown()
