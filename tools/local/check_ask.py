"""22 Dec (Mak): «សួរតាព្រហ្ម» page (docs/ask/) — editors only. Needs the local post server + tools/local/fakegem.py
(ASK_SITE=http://127.0.0.1:8790/ in server/.dev.vars). Run: python3 tools/local/check_ask.py docs"""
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
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412):
        ctx = b.new_context(viewport={"width": w, "height": 915}, is_mobile=True, has_touch=True); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if u.startswith("http://localhost:8000") or u.startswith("http://localhost:8787/api/ask"): return r.continue_()
            return r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        # the test tool's network relay buffers whole replies; to SEE streaming, /api/ask goes straight to the local server
        pg.add_init_script("""(()=>{const f=window.fetch;window.fetch=(u,o)=>f(String(u).replace('https://khmerasian-api.putheamak.workers.dev/api/ask','http://localhost:8787/api/ask'),o)})()""")
        pg.goto("http://localhost:8000/ask/", wait_until="load"); pg.wait_for_timeout(1500)
        return pg, errs
    pn, e0 = page(None)
    chk("signed out: asked to sign in, no question box", "ចូលគណនី" in pn.inner_text("main") and not pn.is_visible("#q"))
    pr, e1 = page(reader)
    chk("reader: private — no question box", "ឯកជន" in pr.inner_text("main") and not pr.is_visible("#q"))
    pe, e2 = page(ed)
    chk("editor: question box, examples, the AI and privacy warning", pe.is_visible("#q") and pe.locator("#ex button").count() == 7 and "ព័ត៌មានផ្ទាល់ខ្លួន" in pe.inner_text("#warn"))
    pe.locator("#ex button", has_text="How do I extend my visa").click(); pe.wait_for_timeout(2500)
    bot = pe.locator(".msg.bot").last.inner_text()
    chk("visa question: answered from the official source, with its link and date", "✓" in bot and "[1]" in bot and "General Department of Immigration" in bot and "២០២៦" in bot, bot[:160])
    chk("source opens the official page", pe.locator(".msg.bot .src").last.get_attribute("href") == "https://www.immigration.gov.kh/")
    # 23 Dec: word by word + next-question chips
    pe.evaluate("""window.__liveSteps=0;new MutationObserver(()=>{if(document.querySelector('.live'))window.__liveSteps++}).observe(document.querySelector('main'),{subtree:true,childList:true,characterData:true})""")
    pe.fill("#q", "Where is the Central Market in Phnom Penh?"); pe.keyboard.press("Enter"); pe.wait_for_timeout(3500)
    chk("answer appears word by word (several updates while written)", pe.evaluate("window.__liveSteps") >= 3, pe.evaluate("window.__liveSteps"))
    last = pe.locator(".msg.bot").last
    chk("the finished answer has numbered sources [1] only", "[1]" in last.inner_text() and "[2]" not in last.inner_text() and last.locator(".src").count() == 1, last.inner_text()[:120])
    chk("3 next-question chips under the answer", last.locator(".nx button").count() == 3)
    nb = pe.locator(".msg.bot").count()
    last.locator(".nx button").first.click(); pe.wait_for_timeout(3000)
    chk("tapping a chip asks it", pe.locator(".msg.bot").count() == nb + 1 and pe.locator(".msg.me").last.inner_text() == "What documents do I need?")
    chk("old chips are removed when a new question is asked", pe.locator(".msg.bot").nth(nb - 1).locator(".nx").count() == 0)
    run = str(int(time.time()) % 100000)
    pe.fill("#q", "When was Angkor Wat built?"); pe.keyboard.press("Enter"); pe.wait_for_timeout(2500)
    last = pe.locator(".msg.bot").last
    chk("general question: answered, marked «⚠️ … មិនបានត្រួតពិនិត្យ», no sources", "មិនបានត្រួតពិនិត្យ" in last.inner_text() and last.locator(".src").count() == 0 and "[3]" not in last.inner_text(), last.inner_text()[:120])
    pe.fill("#q", f"Which passport documents do I need {run}?"); pe.keyboard.press("Enter"); pe.wait_for_timeout(2500)
    last = pe.locator(".msg.bot").last
    chk("official question without a checked source: not guessed", "មិនទាន់មាន" in last.inner_text() and "⚠️" not in last.inner_text(), last.inner_text()[:120])
    pe.click("#logBtn"); pe.wait_for_timeout(1000)
    chk("editor log lists the unanswered question", f"passport documents do I need {run}" in pe.inner_text("#log"))
    pe.locator(f"#log [data-write*='{run}']").click(); pe.wait_for_timeout(800)
    chk("✍️ opens the note form with the question as title", pe.is_visible("#nf") and run in pe.input_value("#nf input[name=title]"))
    pe.fill("#nf input[name=title]", f"Passport office {run}")
    pe.fill("#nf textarea[name=text]", "Passport office hours: Monday to Friday, 8:00–17:00 (checked by Mak).")
    pe.click("#nf button[type=submit]"); pe.wait_for_timeout(1200)
    chk("note saved and listed", "បានរក្សាទុក" in pe.inner_text("#nmsg") and f"Passport office {run}" in pe.inner_text("#nlist"))
    pe.fill("#q", "What are the passport office hours?"); pe.keyboard.press("Enter"); pe.wait_for_timeout(2500)
    last = pe.locator(".msg.bot").last
    chk("the checked note answers first, shown as «ពិនិត្យដោយអ្នកកែសម្រួល»", "✓" in last.inner_text() and "ពិនិត្យដោយអ្នកកែសម្រួល" in last.inner_text(), last.inner_text()[:160])
    pe.screenshot(path="/tmp/ask.png", full_page=True)
    chk("no sideways scroll at 412 px", pe.evaluate("document.documentElement.scrollWidth<=412"))
    errs = e0 + e1 + e2
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
