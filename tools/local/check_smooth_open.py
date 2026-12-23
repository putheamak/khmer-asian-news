"""23 Dec 17:53 (Mak: "the window opens is not smooth"): opening and redrawing the feed. Run: python3 tools/local/check_smooth_open.py docs [picture folder]
Facebook, Telegram and the post server are played by the test. Facebook's fault (width:0 on its own frame) is played too."""
import functools, http.server, json, os, sys, threading, time
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOTS = sys.argv[2] if len(sys.argv) > 2 else None; O = "http://127.0.0.1:8000"
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
HTML = open(f"{DOCS}/index.html", encoding="utf-8").read(); HOOK = "function render(){renderMain();navSync()}"; assert HOOK in HTML
HTML = HTML.replace(HOOK, HOOK + "\nwindow.T={render:()=>render(),posts:()=>UPOSTS,lang:v=>{lang=v}};")   # a handle for this test only
now = time.time(); H = {"Access-Control-Allow-Origin": "*"}
def post(i, link, age): return {"id": i, "created": int(now - age), "text": f"post {i}", "link": link, "platform": "facebook", "status": "approved", "user": {"id": 1, "name": "Mak"}, "topic": "economy"}
REEL, POST, GONE = "https://www.facebook.com/reel/111", "https://www.facebook.com/x/posts/pfbid222", "https://www.facebook.com/reel/333"
POSTS = [post(903, REEL, 30), post(902, POST, 40), post(901, GONE, 50)]
# the frame is written as Facebook writes it: width 0, very tall when narrow
FB = "window.FB={init(){},XFBML:{parse:(el,cb)=>{setTimeout(()=>{const d=el.querySelector('.fb-post,.fb-video');if(!d)return;const s=document.createElement('span');const f=document.createElement('iframe');f.src='https://www.facebook.com/plugins/post.php?x=1';s.append(f);d.append(s);f.style.cssText='border:none;visibility:visible;width:0px;height:300px';const W=f.getBoundingClientRect().width;f.style.height=(W<50?9286:700)+'px';cb&&cb()},200)}}};window.fbAsyncInit&&fbAsyncInit()"
PIC = '<svg xmlns="http://www.w3.org/2000/svg" width="360" height="640"><rect width="360" height="640" fill="#c63"/></svg>'
with sync_playwright() as p:
    exe = "/usr/bin/google-chrome"; b = p.chromium.launch(**({"executable_path": exe} if os.path.exists(exe) else {}))
    def ctx(w=1500, tg=True, old=False):
        c = b.new_context(viewport={"width": w, "height": 1300 if w > 900 else 844}, service_workers="block"); st = {"n": {}, "extra": [], "badpic": False}
        def route(r):
            u = r.request.url; k = "fb" if "/api/fb" in u else "pic" if "fbcdn" in u else "frame" if "plugins/post" in u else "tg" if "t.me/" in u else None
            if k: st["n"][k] = st["n"].get(k, 0) + 1
            if "/api/feed" in u: time.sleep(st.get("slow", 0)); return r.fulfill(json={"posts": st["extra"] + POSTS, "more": False}, headers=H)
            if "/api/fb" in u:
                if "333" in u: return r.fulfill(json={"code": 400, "thumb": None, "title": ""}, headers=H)
                return r.fulfill(json={"code": 200, "thumb": "https://x.fbcdn.net/new.jpg", "w": 360, "h": 640, "title": "Reel"}, headers=H)
            if "fbcdn" in u: return r.abort() if "old.jpg" in u else r.fulfill(body=PIC, content_type="image/svg+xml")
            if "connect.facebook.net" in u: return r.fulfill(body=FB, content_type="text/javascript", headers=H)
            if "facebook.com/plugins" in u: return r.fulfill(body="<p>post</p>", content_type="text/html")
            if "t.me/" in u: return r.fulfill(body="<body style='margin:0'><div style='height:420px;background:#9cf'>photo</div><script>parent.postMessage(JSON.stringify({event:'resize',height:420}),'*')</script>", content_type="text/html") if tg else r.abort()
            if u.split("#")[0] == O + "/": return r.fulfill(body=HTML, content_type="text/html; charset=utf-8")
            if u.startswith(O): return r.continue_()
            return r.abort()
        c.route("**/*", route)
        if old: c.add_init_script("Element.prototype.moveBefore=undefined;delete Element.prototype.moveBefore")
        # diary of what the reader sees: every change of a box between loading and shown, and page jumps
        c.add_init_script("""window.LOG=[];new MutationObserver(m=>m.forEach(x=>{if(x.attributeName==='class'&&x.target.classList&&x.target.classList.contains('fbx')){const a=/\\bready\\b/.test(x.oldValue||''),b=x.target.classList.contains('ready');if(a!==b)LOG.push([x.target.dataset.link||x.target.dataset.tgl||(x.target.querySelector('[data-l]')||{dataset:{}}).dataset.l||'',b])}})).observe(document,{attributes:true,attributeOldValue:true,subtree:true,attributeFilter:['class']})""")
        return c, st
    def opened(c, wait=2500):
        g = c.new_page(); g.errs = []; g.on("pageerror", lambda e: g.errs.append(str(e)[:200])); g.goto(O + "/"); g.wait_for_timeout(wait); return g
    def near(g, l): g.evaluate("l=>{const e=[...document.querySelectorAll('#col .ecard')].find(x=>x.innerHTML.includes(l));e&&e.scrollIntoView({block:'center'})}", l); g.wait_for_timeout(1200)
    BOX = "l=>{const e=[...document.querySelectorAll('#col .fbx')].find(x=>x.outerHTML.includes(l)||(x.closest('.ecard')&&x.closest('.ecard').innerHTML.includes(l)));return e?{h:e.offsetHeight,ready:e.classList.contains('ready'),gone:e.classList.contains('gone')}:null}"
    for w in (1500, 390):
        c, st = ctx(w); c.add_init_script(f"try{{if(!localStorage.kan_fbh)localStorage.kan_fbh=JSON.stringify({{'{POST}':9303}})}}catch(e){{}}")
        g = opened(c)
        near(g, POST); r = g.evaluate(BOX, POST); chk(f"{w}: Facebook post keeps its width, no giant box", r and r["ready"] and 300 < r["h"] < 900, r)
        chk(f"{w}: the old 9303 px height is forgotten", g.evaluate("(JSON.parse(localStorage.kan_fbh)||{})['%s']<900" % POST))
        near(g, GONE); r = g.evaluate(BOX, GONE); chk(f"{w}: removed video = one short line, no player", r and r["gone"] and r["h"] < 80, r)
        # three redraws, with a new post on top
        n0 = dict(st["n"]); g.evaluate("""()=>{LOG.length=0;T.posts().unshift({...T.posts()[0],id:999,link:'',text:'new post'});T.render();T.render();T.render()}"""); g.wait_for_timeout(1500)
        chk(f"{w}: new post is drawn", g.locator('article[data-u="999"]').count() == 1)
        chk(f"{w}: three redraws load nothing again", st["n"] == n0, f"{n0} → {st['n']}")
        chk(f"{w}: no card goes back to grey", not g.evaluate("LOG.filter(x=>!x[1]).length+document.querySelectorAll('#col .fbx.on:not(.ready)').length"), g.evaluate("LOG"))
        chk(f"{w}: each post once", g.evaluate("(()=>{const a=[...document.querySelectorAll('#col article')].map(x=>x.dataset.u||x.dataset.open);return a.length===new Set(a).size&&a.length>3})()"))
        chk(f"{w}: page does not scroll sideways", g.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0)
        if SHOTS: g.screenshot(path=f"{SHOTS}/smooth{w}.png")
        chk(f"{w}: English redraws the words", g.evaluate("(()=>{T.lang('en');T.render();return document.querySelector('.nov')?document.querySelector('.nov').textContent:document.querySelector('.ecard .ehead a').textContent})()").strip() != "", ""); chk(f"{w}: no script errors", not g.errs, str(g.errs)); g.close()
        # second opening on the same device: picture card is there at the first drawing, without the server
        n0 = dict(st["n"]); g = c.new_page(); g.goto(O + "/", wait_until="commit"); g.wait_for_selector("#col .fbc", timeout=5000, state="attached"); g.wait_for_timeout(1500)
        chk(f"{w}: second opening does not ask the server for the picture again", st["n"].get("fb", 0) - n0["fb"] <= 1, f"{n0} → {st['n']}")   # the removed video is asked again, that is right
        g.close()
        g = c.new_page(); g.add_init_script("try{const m=JSON.parse(localStorage.kan_fbi);for(const k in m)m[k].thumb='https://x.fbcdn.net/old.jpg';localStorage.kan_fbi=JSON.stringify(m)}catch(e){}"); g.goto(O + "/"); g.wait_for_timeout(2500)
        chk(f"{w}: an ended picture address is asked once more", g.evaluate("(()=>{const i=document.querySelector('#col .fbc img');return !!i&&!i.hidden&&i.src.includes('new.jpg')})()")); c.close()
    # slow server: posts arrive 3 s late → what was shown stays shown
    c, st = ctx(1500); g = opened(c); g.close(); st["extra"] = [post(904, "", 5)]; st["slow"] = 3
    g = c.new_page(); g.goto(O + "/", wait_until="commit"); g.wait_for_timeout(6000)
    chk("late posts: nothing goes back to grey", not g.evaluate("LOG.filter(x=>!x[1]).length") and g.locator('article[data-u="904"]').count() == 1, g.evaluate("LOG")); c.close()
    # Telegram photo of a radar story
    key = next(s["key"] for s in json.load(open(f"{DOCS}/radar-new.json"))["stories"] if "t.me/" in str((s.get("media") or [{}])[0]))
    for ok in (True, False):
        c, st = ctx(1500, tg=ok); g = c.new_page(); g.goto(O + "/#r" + key); g.wait_for_timeout(1200)
        h0 = g.evaluate("(()=>{const e=document.querySelector('#col [data-tgl]');return e&&[e.offsetHeight,getComputedStyle(e,'::after').content,e.className]})()")
        if ok:
            r = g.evaluate("(()=>{const e=document.querySelector('#col [data-tgl]');return [e.offsetHeight,e.classList.contains('ready'),e.querySelector('iframe').offsetHeight]})()"); chk("Telegram photo opens at its size", r[1] and r[2] == 420, r)
            chk("Telegram height is remembered", g.evaluate("Object.keys(JSON.parse(localStorage.kan_fbh)).some(k=>k.includes('t.me/'))"))
        else:
            chk("Telegram slow: shine with its name, not an empty box", "Telegram" in str(h0), h0); g.wait_for_timeout(15000)
            chk("Telegram not opening: one line with the link", g.locator("#col [data-tgl].gone a[href*='t.me/']").count() == 1)
        c.close()
    # a browser without moveBefore: pictures stay, frames load again as before, nothing breaks
    c, st = ctx(390, old=True); g = opened(c); n0 = dict(st["n"]); g.evaluate("()=>{T.render();T.render()}"); g.wait_for_timeout(1500)
    chk("older browser: video cards stay", st["n"]["fb"] == n0["fb"] and st["n"]["pic"] == n0["pic"], f"{n0} → {st['n']}"); near(g, POST); r = g.evaluate(BOX, POST); chk("older browser: Facebook post is drawn again, right size", r and r["ready"] and r["h"] < 900, r)
print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
