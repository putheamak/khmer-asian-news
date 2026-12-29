"""25 Dec (Mak): «ឯកសារកម្ពុជា / Cambodia Publications» (docs/publications/) — editors only; list, search, chips, two languages, citation,
editor tools, the tab in Ask, the menus. Needs tools/local/start_server.sh. Run: python3 tools/local/check_publications.py docs"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
ed = sign(1001, "Mak"); reader = sign(897000 + int(time.time()) % 9999, "Reader")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
N = len(json.load(open(DOCS + "/publications.json"))["items"])
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, path="/publications/"):
        ctx = b.new_context(viewport={"width": w, "height": h}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000" + path, wait_until="load"); pg.wait_for_timeout(1800); return pg, errs
    a, e0 = page(None); chk("signed out: sign-in message, no list", "ចូលគណនី" in a.inner_text("main") and a.locator("article").count() == 0)
    r, e1 = page(reader); chk("reader: private, no list", "ឯកជន" in r.inner_text("main") and r.locator("article").count() == 0)
    call("/api/pubs/census-2019", {"state": "draft"}, ed)
    for w, h in ((360, 800), (820, 1180), (1440, 900)):
        g, e = page(ed, w, h); chk(f"{w}: editor sees 30 of {N}, more on tap", g.locator("article").count() == 30 and str(N) in g.inner_text("#cnt").translate(str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789"))); g.click("#more"); chk(f"{w}: 60 after a tap", g.locator("article").count() == 60)
        chk(f"{w}: no sideways scroll, buttons tall enough", g.evaluate("document.documentElement.scrollWidth<=innerWidth") and g.evaluate("[...document.querySelectorAll('.acts .btn')].every(x=>x.offsetHeight>=42)"))
        chk(f"{w}: header fits, language switch whole, tabs on one line", g.evaluate("(()=>{const l=document.querySelector('.lng'),r=l.getBoundingClientRect();return r.right<=innerWidth-8&&l.scrollWidth<=l.clientWidth&&[...document.querySelectorAll('.tabs2 a')].every(a=>{const q=document.createRange();q.selectNodeContents(a);return q.getBoundingClientRect().height<34})})()"))
        g.screenshot(path=f"/tmp/pub-{w}.png"); g.click("[data-l=en]"); g.wait_for_timeout(200); chk(f"{w}: English", g.inner_text("h1") == "Cambodia Publications" and "World Bank" in g.inner_text("main")); g.screenshot(path=f"/tmp/pub-en-{w}.png"); chk(f"{w}: no script error", not e, str(e[:1])); g.close()
    g, e = page(ed)
    g.fill("#q", "ត្រី"); g.wait_for_timeout(200); n = g.locator("article").count(); chk("search in Khmer", 1 <= n < N, n)
    g.wait_for_timeout(200); chk("found words are yellow, whole syllables", g.evaluate("[...CSS.highlights.get('found')].map(r=>r.toString()).every(x=>x.includes('ត្រី'))"))
    g.fill("#q", "CDRI migrants"); g.wait_for_timeout(200); chk("search by publisher and word", g.locator("article").count() == 1); g.fill("#q", "census 2019"); g.wait_for_timeout(200); chk("a report far down the list is found", g.locator("#census-2019").count() == 1)
    g.fill("#q", ""); g.click("[data-tp=education]"); g.click("[data-lv=peer]"); g.wait_for_timeout(200); chk("topic + source chips", "frontiers-teacher-educators-2024" in [x.get_attribute("id") for x in g.locator("article").all()] and g.locator("article").count() < 30)
    chk("open-licence abstract shown with its licence", g.locator("article details").count() >= 1 and "CC BY 4.0" in g.locator("article details").text_content())
    g.click("#frontiers-teacher-educators-2024 [data-a=cite]"); g.wait_for_timeout(200); c = g.evaluate("navigator.clipboard.readText()"); chk("citation", c.startswith("Vandy Tep (2024). Teacher educators") and c.endswith("https://doi.org/10.3389/feduc.2024.1328023"), c[:90])
    g.click("[data-tp='']"); g.click("[data-lv='']"); g.fill("#q", "census 2019"); q = g.locator("#census-2019"); chk("old data and draft marked", "ទិន្នន័យចាស់" in q.inner_text() and "រង់ចាំពិនិត្យ" in q.inner_text())
    q.locator("[data-a=edit]").click(); g.locator("#census-2019 textarea[name=km]").fill("សេចក្តីសង្ខេបរបស់ Mak។"); g.locator("#census-2019 form [type=submit]").click(); g.wait_for_timeout(900)
    chk("edit: Mak's words shown and marked checked", "សេចក្តីសង្ខេបរបស់ Mak" in q.inner_text() and "ពិនិត្យដោយនិពន្ធនាយក" in q.inner_text())
    g.reload(); g.wait_for_timeout(1500); g.fill("#q", "census 2019"); g.wait_for_timeout(200); chk("kept after a reload", "សេចក្តីសង្ខេបរបស់ Mak" in g.locator("#census-2019").inner_text())
    # 29 Dec (Mak): the Khmer title can be corrected too; the original stays under it and in the citation; emptied = ours again
    ti = g.locator("#census-2019 h2"); was = ti.inner_text(); orig = g.locator("#census-2019 .t2").inner_text()
    def setti(x):
        g.locator("#census-2019 [data-a=edit]").click(); f = g.locator("#census-2019 textarea[name=tk]"); f.fill(x); f.screenshot(path="/tmp/pub-title.png"); g.locator("#census-2019 form").screenshot(path="/tmp/pub-form.png"); g.locator("#census-2019 form [type=submit]").click(); g.wait_for_timeout(900)
    setti("ចំណងជើងរបស់ Mak"); chk("title: Mak's words, original under it, summary kept", ti.inner_text() == "ចំណងជើងរបស់ Mak" and g.locator("#census-2019 .t2").inner_text() == orig and "សេចក្តីសង្ខេបរបស់ Mak" in q.inner_text() and "បកប្រែដោយ AI" not in q.inner_text())
    g.locator("#census-2019 [data-a=cite]").click(); g.wait_for_timeout(200); chk("title: the citation keeps the original", orig[:40] in g.evaluate("navigator.clipboard.readText()"))
    g.reload(); g.wait_for_timeout(1500); g.fill("#q", "ចំណងជើងរបស់"); g.wait_for_timeout(200); chk("title: kept after a reload and found by search", g.locator("#census-2019").count() == 1); setti(""); g.fill("#q", "census 2019"); g.wait_for_timeout(200); chk("title: emptied = ours again", ti.inner_text() == was, ti.inner_text()[:60])
    g.locator("#census-2019 [data-a=hide]").click(); g.wait_for_timeout(700); chk("hidden, can be shown again", g.locator("#census-2019.hid [data-a=draft]").count() == 1); call("/api/pubs/census-2019", {"state": "draft"}, ed)
    s, e2 = page(ed, path="/publications/#cas-2025"); chk("a shared link opens at its entry", s.locator("#cas-2025.tg").count() == 1 and abs(s.locator("#cas-2025").bounding_box()["y"]) < 300)
    s.locator("#cas-2025 .acts a[href^='/ask/']").click(); s.wait_for_timeout(1500); chk("Ask opens with the question written, not sent", "អង្កេតកសិកម្មកម្ពុជា ឆ្នាំ២០២៥" in s.input_value("#q") and s.locator(".msg").count() == 0); chk("tab in Ask", s.locator(".tabs2 a[href='/publications/']").is_visible()); s.screenshot(path="/tmp/pub-ask.png")
    m, e3 = page(ed, 1440, 900, "/"); chk("menu: only Ask, no second link", m.locator("#navItems a[href='/ask/']").count() == 1 and m.locator("a[href='/publications/']").count() == 0); m2, e4 = page(reader, 1440, 900, "/"); chk("menu: not for readers", m2.locator("a[href='/publications/']").count() == 0)
    k, e6 = page(ed); chk("Khmer: every title in Khmer, the original under it", all(any("\u1780" <= c <= "\u17ff" for c in x) for x in k.locator("h2").all_inner_texts()) and k.locator(".t2").count() == 30); k.screenshot(path="/tmp/pub-km.png")
    k.click("[data-l=en]"); k.wait_for_timeout(200); chk("English: original titles only", k.locator(".t2").count() == 0 and "World Bank" in k.inner_text("main"))
    chk("no script errors", not (e0 + e1 + e + e2 + e6), str((e0 + e1 + e + e2 + e6)[:2])); b.close()
print("ALL PASS" if not fails else f"FAILED {fails}"); sys.exit(bool(fails))
