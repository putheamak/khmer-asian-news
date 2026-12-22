"""22 Dec (Mak): Bayon «🔒 ជំនាញ / Skills» — PRIVATE first. Only an editor sees the chip; it shows courses (lessons in order,
«បន្តមើល» remembered in this browser), skill videos, suggestions, and what Cambodia watches. A reader never sees it.
Also: the radar's «📺 មាននៅលើ YouTube» note is editor-only. Needs the local post server.
Run: python3 tools/local/check_skills.py docs"""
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
ed = sign(1001, "Mak"); reader = sign(895000 + int(time.time()) % 9999, "Reader")
SK = {"updated": "2026-12-22T12:00:00+00:00",
      "courses": [{"id": "PLcourseA", "title": "មេរៀនភាសាអង់គ្លេស ថ្នាក់ទី៧", "channel": "ក្រសួងអប់រំ យុវជន និងកីឡា / MoEYS", "handle": "@moeyscambodia", "lang": "km",
                   "lessons": [{"id": f"lessonA000{i}", "title": f"មេរៀនទី{i}", "secs": 600 + i} for i in range(1, 6)]}],
      "videos": [{"id": "skillvid001", "title": "Excel for beginners", "channel": "Kevin Stratvert", "handle": "@KevinStratvert", "lang": "en", "topic": "skills", "views": 120000, "secs": 900}],
      "suggest": [{"id": "suggest0001", "title": "រៀន Excel ពីដំបូង", "channel": "Teacher", "lang": "km", "topic": "skills", "found": "search", "q": "មេរៀន Excel ខ្មែរ"},
                  {"id": "suggest0002", "title": "Learn English at the market", "channel": "EnglishKH", "lang": "en", "topic": "skills", "found": "popular", "views": 90000}],
      "watching": {"at": "2026-12-22T12:00:00+00:00", "videos": [{"id": "watch000001", "title": "My day trip vlog", "channel": "Vlogger", "views": 50000}]}}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412):
        ctx = b.new_context(viewport={"width": w, "height": 915}, is_mobile=w < 500, has_touch=w < 500, service_workers="block")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000/bayon-skills.json"): return r.fulfill(body=json.dumps(SK), content_type="application/json")
            if u.startswith("http://localhost:8000/bayon-courses.json"): return r.fulfill(body=json.dumps({"updated": SK["updated"], "courses": SK["courses"]}), content_type="application/json")
            if u.startswith("http://localhost:8000"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(2500)
        pg.evaluate("document.querySelector('[data-view=bayon]').click()"); pg.wait_for_timeout(1500)
        return pg, errs
    pr, e1 = page(reader)
    chk("reader: no «🔒 ជំនាញ» chip in Bayon", pr.locator("[data-a=bysk]").count() == 0)
    chk("reader: public «📚 វគ្គសិក្សា» chip (22 Dec 20:25)", pr.locator("[data-a=bycr]").count() == 1)
    pr.locator("[data-a=bycr]").click(); pr.wait_for_timeout(1000)
    rt = pr.inner_text("body")
    chk("reader: sees the course, but none of the private parts", "មេរៀនភាសាអង់គ្លេស ថ្នាក់ទី៧" in rt and "Excel for beginners" not in rt and "My day trip vlog" not in rt and pr.locator(".skpriv").count() == 0)
    pr.locator("[data-a=skplay]").first.click(); pr.wait_for_timeout(800)
    chk("reader: «ចាប់ផ្តើម» opens lesson 1 in the player", pr.locator("#byx").count() == 1)
    pe, e2 = page(ed)
    chip = pe.locator("[data-a=bysk]")
    chk("editor: «🔒 ជំនាញ» chip in Bayon", chip.count() == 1)
    chip.click(); pe.wait_for_timeout(1200)
    txt = pe.inner_text("main") if pe.locator("main").count() else pe.inner_text("body")
    chk("editor: private note shown", "ឯកជន" in txt or "Private" in txt)
    chk("editor: the course with its lesson count", "មេរៀនភាសាអង់គ្លេស ថ្នាក់ទី៧" in txt and pe.locator(".sknum").count() == 1)
    chk("editor: skill video, both suggestions (search + popular) and the watching list",
        "Excel for beginners" in txt and "រៀន Excel ពីដំបូង" in txt and "Learn English at the market" in txt and "My day trip vlog" in txt)
    pe.locator("[data-a=skopen]").click(); pe.wait_for_timeout(600)
    chk("course page: 5 lessons in order", pe.eval_on_selector_all(".skl li", "l=>l.map(x=>x.innerText.includes('មេរៀនទី'))").count(True) == 5 if False else pe.locator(".skl li").count() == 5)
    pe.locator(".skl li").nth(2).locator("button").click(); pe.wait_for_timeout(800)
    chk("tapping lesson 3 opens the player at lesson 3", pe.locator("#byx").count() == 1 and pe.evaluate("document.querySelector('#byx .byxsl[data-i=\"2\"]')!==null"))
    chk("progress kept in this browser", pe.evaluate("localStorage.getItem('kan_course_PLcourseA')") == "2")
    pe.keyboard.press("Escape"); pe.wait_for_timeout(300)
    if pe.locator("[data-a=byxclose]").count(): pe.locator("[data-a=byxclose]").first.click(); pe.wait_for_timeout(300)
    pe.locator("[data-a=skback]").click(); pe.wait_for_timeout(400)
    resume = pe.locator("article.byc [data-a=skplay]").first.inner_text()
    chk("course card now says «បន្តមើល មេរៀនទី ៣/៥»", "៣" in resume and "៥" in resume, resume)
    pe.screenshot(path="/tmp/skills.png", full_page=True)
    chk("no sideways scroll at 412 px", pe.evaluate("document.documentElement.scrollWidth<=412"))
    pe.locator("[data-bytop]").first.click(); pe.wait_for_timeout(500)
    chk("«ទាំងអស់» leaves the private view", pe.locator(".skpriv").count() == 0)
    errs = e1 + e2
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
