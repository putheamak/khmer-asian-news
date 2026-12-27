"""22 + 27 Dec (Mak): Bayon courses and «បំណិនជីវិត / Life skills» for everyone; «🔒 Skills» = his review folder (new finds, Cambodia, songs, teachers' courses) with Show / Hide.
A reader never sees what waits; after «បង្ហាញ» he does. Needs the local post server.  Run: python3 tools/local/check_skills.py docs [pictures folder]"""
import sys, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    chk = "\n".join(f"{k}={d[k]}" for k in sorted(d)); d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), chk.encode(), hashlib.sha256).hexdigest()
    return call("/api/auth/telegram", d)["token"]
ed = sign(1001, "Mak"); reader = sign(895000 + int(time.time()) % 9999, "Reader")
v = lambda i, t, **k: {"id": i, "title": t, "channel": "C", "handle": "channel/UCx", "lang": "km", "topic": "skills", "g": "computer", "tier": "A", "views": 900, "secs": 600, "short": False, "published": "2026-12-20", **k}
LIFE = {"updated": "x", "watching": {"videos": [{"id": "watch000001", "title": "My day trip vlog", "channel": "Vlogger", "views": 50000}]},
        "videos": [v(f"excel{i:06d}", f"Excel មេរៀន {i}") for i in range(12)] + [v("bbcen000001", "BBC English", lang="en", g="en"), v("newskill001", "WAIT ជួសជុលម៉ូតូ", g="home", tier="B", r=1),
                   v("songwait001", "WAIT ចម្រៀង", topic="songs", g="songs", tier="B", r=1), v("cambwait001", "WAIT Phnom Penh food", topic="cambodia", g="cambodia", tier="B", r=1)]}
les = lambda a: [{"id": f"{a}{i:05d}", "title": f"មេរៀនទី{i}", "secs": 600} for i in range(5)]
CRS = {"updated": "x", "courses": [{"id": "PLopenCourse01", "title": "ថ្នាក់ទី៧", "channel": "MoEYS", "handle": "@m", "lang": "km", "lessons": les("lesson")}, {"id": "PLwaitCourse_-01", "title": "WAIT Excel course", "channel": "Teacher", "handle": "playlist?list=PLx", "lang": "km", "r": 1, "lessons": les("waitle")}]}
for i in ("newskill001", "songwait001", "cambwait001", "PLwaitCourse_-01"): call("/api/bayon/" + i, {"action": "clear"}, ed)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)).serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, real=False, hash_=""):
        pg = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900, service_workers="block").new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if not real and "bayon-life.json" in u: return r.fulfill(body=json.dumps(LIFE), content_type="application/json")
            if not real and "bayon-courses.json" in u: return r.fulfill(body=json.dumps(CRS), content_type="application/json")
            if u.startswith("http://localhost:8000"): return r.continue_()
            if "i.ytimg.com" in u: return r.fulfill(body='<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360"><rect width="480" height="360" fill="#8aa"/></svg>', content_type="image/svg+xml")
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000/index.html" + hash_, wait_until="load"); pg.wait_for_timeout(2500)
        if not hash_: pg.evaluate("document.querySelector('[data-view=bayon]').click()"); pg.wait_for_timeout(2600)
        return pg, errs
    lf = lambda pg, k: pg.locator(f"[data-a=bylf][data-k={k}]")
    pr, e1 = page(reader)
    chk("reader: no «🔒 Skills», no song or Cambodia tab yet", pr.locator("[data-a=bysk]").count() == 0 and lf(pr, "songs").count() == 0 and lf(pr, "cambodia").count() == 0)
    lf(pr, "skills").click(); pr.wait_for_timeout(500); rt = pr.inner_text("body")
    chk("reader: Life skills by subject, nothing that waits", "BBC English" in rt and "WAIT" not in rt and "vlog" not in rt and pr.locator(".byc").count() == 10)
    pr.locator("[data-a=lfmore]").first.click(); pr.wait_for_timeout(300); chk("reader: «មើលបន្ថែម» shows the rest", pr.locator(".byc").count() == 13 and pr.locator("[data-a=lfmore]").count() == 0)
    pr.locator("[data-a=byopen]").nth(3).click(); pr.wait_for_timeout(600); chk("reader: the player opens at the tapped video", "excel000003" in pr.locator("#byx iframe").first.get_attribute("src")); pr.go_back(); pr.wait_for_timeout(400)
    pr.locator("[data-a=bycr]").click(); pr.wait_for_timeout(900); rt = pr.inner_text("body"); chk("reader: courses without the waiting one", "ថ្នាក់ទី៧" in rt and "WAIT" not in rt)
    pe, e2 = page(ed); pe.locator("[data-a=bysk]").click(); pe.wait_for_timeout(1200); et = pe.inner_text("body")
    chk("editor: the review folder has the new skill, Cambodia, song, course, and what people watch", all(x in et for x in ("WAIT ជួសជុលម៉ូតូ", "WAIT Phnom Penh food", "WAIT ចម្រៀង", "WAIT Excel course", "vlog")) and "Excel មេរៀន" not in et)
    if OUT: pe.screenshot(path=f"{OUT}/review-test.png", full_page=True)
    for i in ("newskill001", "songwait001", "PLwaitCourse_-01"): pe.locator(f'[data-act=show][data-vid="{i}"]').first.click(); pe.wait_for_timeout(700)
    pe.locator('[data-act=hide][data-vid="cambwait001"]').click(); pe.wait_for_timeout(700)
    chk("editor: the folder is empty after his choices", "WAIT" not in pe.inner_text("body"), pe.inner_text(".byv")[-160:].replace("\n", " "))
    p3, e3 = page(None); chk("visitor: the song tab is there, the Cambodia tab is not", lf(p3, "songs").count() == 1 and lf(p3, "cambodia").count() == 0)
    lf(p3, "songs").click(); p3.wait_for_timeout(400); chk("visitor: the song is shown", "WAIT ចម្រៀង" in p3.inner_text("body"))
    chk("visitor: the heading is «ស្តាប់ច្រើនបំផុត» with its period", "ស្តាប់ច្រើនបំផុត" in p3.locator(".skh").first.inner_text() and "៧ ថ្ងៃ" in p3.inner_text("body"))
    p3.locator("[data-a=bycr]").click(); p3.wait_for_timeout(900); chk("visitor: the teacher's course is shown", "WAIT Excel course" in p3.inner_text("body"))
    p4, e4 = page(None, hash_="?l=en#by-songwait001"); p4.wait_for_timeout(2500); chk("a shared link opens the song", p4.locator("#byx iframe").count() == 1)
    p5, e5 = page(None, hash_="?l=en#by-cambwait001"); p5.wait_for_timeout(2500); chk("a shared link of a hidden video opens nothing", p5.locator("#byx").count() == 0)
    for i in ("newskill001", "songwait001", "cambwait001", "PLwaitCourse_-01"): call("/api/bayon/" + i, {"action": "clear"}, ed)
    for w, h, n in ((360, 740, "phone"), (820, 1180, "tablet"), (1366, 768, "computer")):
        for tok, who in ((None, "reader"), (ed, "editor")):
            q, e = page(tok, w, h, real=True); (lf(q, "skills") if who == "reader" else q.locator("[data-a=bysk]")).click(); q.wait_for_timeout(1500)
            chk(f"{n} {who}: real data, no sideways scrolling, no errors", q.evaluate("document.documentElement.scrollWidth<=innerWidth+1") and not e, f"{q.locator('.byc').count()} cards {e}")
            if OUT: q.screenshot(path=f"{OUT}/life-{n}-{who}.png")
    chk("no script errors", not (e1 + e2 + e3 + e4 + e5), str(e1 + e2 + e3 + e4 + e5)); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(bool(fails))
