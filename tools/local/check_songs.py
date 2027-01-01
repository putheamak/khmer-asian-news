"""1 Jan 2027 (Mak): the song player in the left bar. Run: python3 tools/local/check_songs.py docs [pictures folder]   (no server needed; YouTube's player is played by a stand-in)"""
import functools, http.server, json, sys, threading
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; SHOT = sys.argv[2] if len(sys.argv) > 2 else ""
SONGS = json.load(open(DOCS + "/songs.json"))["songs"]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
YT = """<body style="background:#223;color:#fff">player<script>let id=location.pathname.split('/').pop();window.log=[id];const say=(event,info)=>parent.postMessage(JSON.stringify({event,info}),'*');
addEventListener('message',e=>{const d=JSON.parse(e.data);if(d.event==='listening')setTimeout(()=>say('onStateChange',1),50);if(d.event!=='command')return;
if(d.func==='loadVideoById'){id=d.args[0];log.push(id);say('onStateChange',-1);if(window.badId===id)say('onError',150);else say('onStateChange',1)}if(d.func==='pauseVideo')say('onStateChange',2);if(d.func==='playVideo')say('onStateChange',1)});window.end=()=>say('onStateChange',0)</script>"""
fails = []
def chk(label, got, want):
    print(f"{label}: {got}" + ("" if got == want else f"   <-- want {want}"))
    if got != want: fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w, h, hide=()):
        ctx = b.new_context(viewport={"width": w, "height": h}, service_workers="block"); pg = ctx.new_page(); pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if u.startswith("http://localhost:8000"): r.continue_()
            elif "/api/bayon" in u: r.fulfill(status=200, headers={"access-control-allow-origin": "http://localhost:8000", "access-control-allow-credentials": "true"}, content_type="application/json", body=json.dumps({"show": [s["id"] for s in SONGS], "hide": list(hide)}))
            elif "youtube-nocookie.com/embed" in u: r.fulfill(status=200, content_type="text/html", body=YT)
            elif "ytimg" in u: r.fulfill(status=200, content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><rect width="320" height="180" fill="#467"/></svg>')
            else: r.abort()
        pg.route("**/*", route); pg.goto("http://localhost:8000/index.html"); pg.wait_for_timeout(3500); return pg
    for w, h in ((1366, 768), (1100, 800), (985, 700)):
        print("==", w, h); pg = page(w, h); box = lambda s: pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),r.top>=0&&r.bottom<=innerHeight+1]}", s)
        chk("nothing plays by itself", pg.locator("#mus iframe").count(), 0)
        chk("in sight without scrolling", box("#mus")[2], True)
        if SHOT: pg.screenshot(path=f"{SHOT}/songs-{w}-idle.png")
        pg.click("#mus .musn"); pg.wait_for_timeout(700); v = box("#mus .musv")
        chk("player at least 200x200 and in sight", (v[0] >= 200, v[1] >= 200, v[2]), (True, True, True))
        fr = next(f for f in pg.frames if "nocookie" in f.url)
        chk("plays #1", fr.evaluate("log"), [SONGS[0]["id"]])
        fr.evaluate("end()"); pg.wait_for_timeout(400); chk("non-stop: the next one follows", fr.evaluate("log")[-1], SONGS[1]["id"])
        fr.evaluate(f"window.badId='{SONGS[2]['id']}'"); fr.evaluate("end()"); pg.wait_for_timeout(1500); chk("a refused song is skipped", fr.evaluate("log")[-1], SONGS[3]["id"])
        pg.evaluate("document.querySelector('[data-view=bayon]').click()"); pg.wait_for_timeout(800); chk("keeps playing in another tab of the app", next(f for f in pg.frames if "nocookie" in f.url).evaluate("log.length"), 4)
        pg.click("#mus [data-song=list]"); pg.wait_for_timeout(200); chk("list", pg.locator("#mus .musl li").count(), len(SONGS)); chk("numbers = places in the chart", [x for x in pg.evaluate("[...document.querySelectorAll('#mus .musl i')].map(e=>e.textContent)")][:3], ["".join("០១២៣៤៥៦៧៨៩"[int(c)] for c in str(s["rk"])) for s in SONGS[:3]])
        if SHOT: pg.screenshot(path=f"{SHOT}/songs-{w}-playing.png")
        pg.evaluate("document.querySelectorAll('#mus .musl button')[27].click()"); pg.wait_for_timeout(200); chk("choose #28", fr.evaluate("log")[-1], SONGS[27]["id"])
        pg.click("#mus [data-song=non]"); n = fr.evaluate("log.length"); fr.evaluate("end()"); pg.wait_for_timeout(300); chk("non-stop off: stops at the end", fr.evaluate("log.length"), n)
        pg.click("#mus [data-song=non]"); pg.evaluate("[...document.querySelectorAll('#mus .musl button')].pop().click()"); pg.wait_for_timeout(200); chk("the last one", fr.evaluate("log")[-1], SONGS[-1]["id"]); pg.click("#mus [data-song=next]"); pg.wait_for_timeout(200); chk("round again", fr.evaluate("log")[-1], SONGS[0]["id"])
        pg.evaluate("document.body.insertAdjacentHTML('beforeend','<iframe src=\"https://www.youtube-nocookie.com/embed/xxxxxxxxxxx?autoplay=1\"></iframe>')"); pg.wait_for_timeout(300); chk("another video pauses the song", pg.inner_text("#mus .musp"), "▶")
        pg.evaluate("document.querySelector('[data-lang=en]').click()"); pg.wait_for_timeout(300); chk("English", pg.inner_text("#mus .mush span"), "🎵 Most visited songs"); chk("language change keeps the player", pg.locator("#mus iframe").count(), 1)
        pg.click("#mus [data-song=close]"); chk("closed", pg.locator("#mus iframe").count(), 0); chk("page errors", pg.errs, [])
    pg = page(1366, 768, [SONGS[0]["id"]]); chk("a song Mak hid is not there", SONGS[1]["title"].split()[0] in pg.inner_text("#mus .musn"), True)
    V = next(x for x in SONGS if x["id"] == "OVB_ywCnidY") if any(x["id"] == "OVB_ywCnidY" for x in SONGS) else None
    for w, h in ((360, 640), (412, 900), (768, 1024), (1366, 768)):
        print("== song page and story", w, h); pg = page(w, h); chk("no player by itself on phones", pg.locator("#mus").is_visible(), w >= 980)
        if V:
            pg.goto("http://localhost:8000/index.html?a=1#rsong-vannda-round1-20270101"); pg.wait_for_timeout(3500)
            if pg.locator("[data-sggo]").count():
                chk("story button: the song's place now", "លេខ " + "".join("០១២៣៤៥៦៧៨៩"[int(c)] for c in str(V.get("rk", ""))) in pg.inner_text("[data-sggo]"), True)
                if SHOT: pg.screenshot(path=f"{SHOT}/story-{w}.png")
                pg.click("[data-sggo]"); pg.wait_for_timeout(2500)
            else: fails.append("no story button"); print("NO STORY BUTTON")
        else: pg.goto("http://localhost:8000/index.html?a=1#songs"); pg.wait_for_timeout(3500)
        nums = pg.evaluate("[...document.querySelectorAll('.rkno')].map(e=>e.textContent)"); chk("song page opened, same numbers", nums, ["#" + "".join("០១២៣៤៥៦៧៨៩"[int(c)] for c in str(x["rk"])) for x in SONGS if x.get("rk")])
        if SHOT: pg.screenshot(path=f"{SHOT}/page-{w}.png")
        chk("still silent", pg.locator("#mus iframe").count(), 0); pg.click("[data-song=all]"); pg.wait_for_timeout(900)
        v = pg.evaluate("(()=>{const r=document.querySelector('#mus .musv').getBoundingClientRect(),m=document.querySelector('#mus').getBoundingClientRect(),b=document.querySelector('.bottom').getBoundingClientRect();return [r.width>=200&&r.height>=200,m.top>=0&&m.bottom<=innerHeight+1,!b.height||m.bottom<=b.top+1,document.documentElement.scrollWidth<=innerWidth,Math.round(m.height)]})()"); print("height", v[4]); chk("player ≥200x200, in sight, above the buttons, page not wider", v[:4], [True] * 4)
        fr = next(f for f in pg.frames if "nocookie" in f.url); chk("plays the first", fr.evaluate("log[0]"), SONGS[0]["id"]); fr.evaluate("end()"); pg.wait_for_timeout(400); chk("then the next", fr.evaluate("log[1]"), SONGS[1]["id"])
        if SHOT: pg.screenshot(path=f"{SHOT}/playall-{w}.png")
        pg.evaluate("document.querySelector('[data-view=talk]').click()"); pg.wait_for_timeout(700); chk("goes on in News", next(f for f in pg.frames if "nocookie" in f.url).evaluate("log.length"), 2)
        pg.evaluate("[...document.querySelectorAll('#mus [data-song=close]')].find(b=>b.offsetParent).click()"); pg.wait_for_timeout(200); chk("closed", (pg.locator("#mus iframe").count(), pg.locator("#mus").is_visible()), (0, w >= 980)); chk("page errors", pg.errs, [])
    b.close()
srv.shutdown(); print("FAIL: " + ", ".join(fails) if fails else "OK"); sys.exit(1 if fails else 0)
