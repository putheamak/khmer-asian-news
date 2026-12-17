"""Audit #3 (17 Dec): readers' posts beyond the newest 50 must be reachable in Home, Latest, a topic, search and #hashtag.
Needs the post server running locally with more than 60 public posts:
  cd server && npx wrangler dev --local   (and BASE=http://localhost:8787 node --test test/api.test.mjs once, for posts)
Run:  python3 tools/local/check_reader_paging.py docs
The site's server address is sent to the local server; the page is served on localhost:8000 (an allowed origin)."""
import sys, threading, http.server, functools, json, urllib.request, urllib.parse
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"

def every(params=""):
    """all public posts the server has for these filters, by walking the pages"""
    out, cur = [], ""
    while True:
        r = json.load(urllib.request.urlopen(f"{LOCAL}/api/feed?{params}{cur}"))
        out += r["posts"]
        if not r["more"]: return out
        cur = f"&before={r['posts'][-1]['created']}&bid={r['posts'][-1]['id']}"

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS))
threading.Thread(target=srv.serve_forever, daemon=True).start()

allp = every(); print("server has", len(allp), "public reader posts")
assert len(allp) > 60, "seed more posts first"
oldest = [x for x in allp if len((x["text"] or "").strip()) >= 22][-1]
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 412, "height": 915}, service_workers="block")
    pg = ctx.new_page(); errs = []; feeds = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    def route(r):
        u = r.request.url
        if u.startswith(LIVE):
            if "/api/feed" in u: feeds.append(u[len(LIVE):])
            resp = r.fetch(url=LOCAL + u[len(LIVE):]); return r.fulfill(response=resp)
        if u.startswith("http://localhost:8000"): return r.continue_()
        return r.abort()
    pg.route("**/*", route)
    pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(3000)
    start = [f for f in feeds if "following" not in f]
    print("feed requests at start:", start)
    if start != ["/api/feed"]: fails.append("start should ask only for the newest 50 once")

    def to_end(label, want):
        for i in range(120):
            pg.evaluate("scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(250)
            if not pg.evaluate("!!document.getElementById('more')"): break
        ids = pg.evaluate("[...document.querySelectorAll('#col article[data-u]')].map(a=>+a.dataset.u)")
        miss = [x["id"] for x in want if x["id"] not in ids]
        print(f"{label}: shown {len(ids)} of {len(want)}, missing {len(miss)}, dupes {len(ids)-len(set(ids))}")
        extra = len(set(ids) - {x['id'] for x in want})
        if extra: print('   extra posts not matching:', extra)
        if miss or extra or len(ids) != len(set(ids)): fails.append(label)
        return ids

    for f in ("latest", "foryou"):
        pg.evaluate(f"()=>{{document.querySelector('[data-feed={f}]').click();scrollTo(0,0)}}"); pg.wait_for_timeout(600)
        ids = to_end("home " + f, allp)
        if f == "latest":
            order = [x["id"] for x in allp]
            if [i for i in ids if i in order] != order: fails.append("latest order")
    # a topic (economy) through its button, a search that matches only the oldest posts, a #hashtag on old posts
    def search(words):
        pg.evaluate("w=>{const qi=document.getElementById('q');qi.value=w;qi.dispatchEvent(new Event('input',{bubbles:true}));scrollTo(0,0)}", words)
        pg.wait_for_timeout(1500)
    pg.evaluate("()=>{const b=document.querySelector('[data-topic=economy]');b.click();scrollTo(0,0)}"); pg.wait_for_timeout(1500)
    to_end("topic economy", every("topic=economy"))
    pg.evaluate("()=>{const b=document.querySelector('[data-feed=latest]');if(b)b.click()}")
    words = oldest["text"][:22].lower()
    pg.evaluate("()=>{const b=document.querySelector('#bottom [data-view=home],#navItems [data-view=home]');if(b)b.click()}"); pg.wait_for_timeout(800)
    search(words); to_end("search " + repr(words), every("q=" + urllib.parse.quote(words)))
    tags = sorted({w for x in allp[50:] for w in (x["text"] or "").split() if w.startswith("#")})
    if tags:
        search(tags[0]); to_end("hashtag " + tags[0], every("q=" + urllib.parse.quote(tags[0])))
    search("zzqq-nothing"); print("no result text shown:", pg.evaluate("!!document.querySelector('#col .empty')"))
    print("errors", errs); fails += errs
    b.close()
srv.shutdown()
print("FAIL: " + ", ".join(map(str, fails)) if fails else "OK")
sys.exit(1 if fails else 0)
