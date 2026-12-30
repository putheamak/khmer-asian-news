"""30 Dec 15:47 (Mak): PDF documents of Pages, private test: the switch of a Page, the post window, the closed file, the check, the review desk. Needs tools/local/start_server.sh. Run: python3 tools/local/check_docs.py docs"""
import re, sys, threading, http.server, functools, json, urllib.error, hashlib, hmac, time, urllib.request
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
ed = sign(1001, "Mak"); reader = sign(990001, "Reader")
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
PNG = __import__("base64").b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
class S(http.server.BaseHTTPRequestHandler):      # a small website: a story, a PDF, a page that refuses
    def log_message(self, *a): pass
    def do_GET(self):
        def out(b, ct, code=200): self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        p = self.path
        if p.startswith("/story"): return out('<title>x</title><meta property="og:title" content="Panha wins in Tokyo"><meta property="og:description" content="The Cambodian fighter won in the second round."><meta property="og:image" content="/pic.png">'.encode(), "text/html; charset=utf-8")
        if p.startswith("/pic"): return out(PNG, "image/png")
        if p.endswith(".pdf"): return out(b"%PDF" + b"0" * 300000, "application/pdf")
        out(b"no", "text/html", 403)
threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", 8123), S).serve_forever, daemon=True).start(); SITE = "http://localhost:8123"
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
J = json.load(open(DOCS + "/opportunities.json")); J["items"].append({**J["items"][0], "id": "opp-test-new", "title": "Test call", "title_km": "សាកល្បង"}); J["items"][-1].pop("public", None)      # a new call that waits
J["items"][-1].pop("closes", None); J["items"][-1]["always"] = True
FUND = [x for x in J["items"] if x["tab"] == "fund"]; STUDY = [x for x in J["items"] if x["tab"] == "study"]
NOW = "2026-12-30T09:00:00+07:00"      # the test always runs on this day
sys.path.insert(0, DOCS + '/../tools'); import doc_check as DC
SAMPLE = DC.samples()
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, path="/opportunities/", now=NOW):
        ctx = b.new_context(viewport={"width": w, "height": h}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); pg.clock.set_fixed_time(now) if now else None; errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        def route(r):
            u = r.request.url
            if "/api/link?url=https%3A%2F%2Fnews.example.com" in u: return r.fulfill(json={"card": {"t": "Panha wins in Tokyo", "d": "", "i": None, "k": None}})
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "/opportunities.json" in u: return r.fulfill(json=J)
            return r.continue_() if u.startswith(("http://localhost:8000", SITE)) else r.abort()
        pg.route("**/*", route)
        if token: pg.add_init_script(f"try{{localStorage.setItem('kan_session',{json.dumps(token)})}}catch(e){{}}")
        pg.goto("http://localhost:8000" + path, wait_until="load"); pg.wait_for_timeout(1800); return pg, errs
    n = str(int(time.time()))[-6:]; call("/api/me/adult", {"adult": True}, ed)
    pid = call("/api/me/pages", {"name_km": "មេសរី " + n, "name_en": "MESRI " + n, "handle": "mesri" + n, "kind": "business", "site": "https://mesri.org", "about": ""}, ed)["page"]["id"]; call(f"/api/mod/pages/{pid}", {"action": "approve"}, ed); call("/api/mod/docs", {"live": False}, ed)
    KEY = hmac.new(b"localtest", b"cards-job", hashlib.sha256).hexdigest()
    def job(path="", body=None): return urllib.request.urlopen(urllib.request.Request(LOCAL + "/api/job/docs" + path, data=body, headers={"X-Job-Key": KEY}, method="POST" if body else "GET")).read()
    def scan():      # the real rules of the job (the virus scanner itself runs only on GitHub)
        for d in json.loads(job())["docs"]: job("/" + d["key"], json.dumps(DC.pdf_rules(job("/" + d["key"]))).encode())
    F = lambda name, data: {"name": name, "mimeType": "application/pdf", "buffer": data}
    for w, hh in ((1440, 900), (360, 800)):
        first = w == 1440; g, e = page(ed, w, hh, "/", None)
        g.locator("[data-a=newpost]:visible").first.click(); g.wait_for_timeout(500); chk(f"{w}: the PDF button is there", g.locator("[data-a=pickdoc]").is_visible())
        g.set_input_files("#cDoc", F("evil.pdf", b"MZ not a pdf")); g.wait_for_timeout(500); chk(f"{w}: a false PDF is refused, the reason stays in the window", "PDF" in g.inner_text(".doce") and g.locator(".cdoc").count() == 0); g.wait_for_timeout(5000); chk(f"{w}: … still there after 5 seconds", g.locator(".doce").is_visible())
        g.set_input_files("#cFile" if first else "#cDoc", F("Community_water_2026.pdf", SAMPLE["web link"][0])); g.wait_for_timeout(700)
        if first:      # no Page is allowed yet: the PDF chosen with the PHOTO button asks for the Page and allows it with one tap
            chk("no Page allowed: the window asks which Page", g.locator(".docask [data-a=docpage]").count() >= 1 and "អនុញ្ញាត" in g.inner_text(".docask") and g.locator(".doce").count() == 0); g.screenshot(path="/tmp/doc-ask.png"); g.locator(f"[data-a=docpage][data-id='{pid}']").click()
        g.wait_for_timeout(1800); chk(f"{w}: name proposed, Page chosen", g.input_value("#cDocN") == "Community water 2026" and g.input_value("#cAs") == str(pid)); g.screenshot(path=f"/tmp/doc-{w}-comp.png"); bg = g.evaluate("(()=>{let e=document.querySelector('.cdoc');while(e){const b=getComputedStyle(e).backgroundColor;if(b!=='rgba(0, 0, 0, 0)')return b;e=e.parentElement}})()"); fg = g.evaluate("getComputedStyle(document.querySelector('.cdoc .chk')).color"); lum = lambda c: sum(float(v) for v in re.findall(r"[\d.]+", c)[:3]); chk(f"{w}: the words can be read", abs(lum(bg) - lum(fg)) > 350, f"{fg} on {bg}")
        g.fill("#cTxt", "សូមអានរបាយការណ៍នេះ"); g.select_option("#cAs", ""); g.wait_for_timeout(300); chk(f"{w}: it cannot be switched to the personal account", g.input_value("#cAs") == str(pid))
        g.locator("[data-a=csend]").click(); g.wait_for_timeout(500); chk(f"{w}: not sent without the rights box, the reason is written", g.locator(".doce").is_visible() and g.locator(".cdoc").count() == 1 and g.input_value("#cTxt") != "")
        g.check("#cDocR"); g.fill("#cDocN", "ការគ្រប់គ្រងទឹក " + n + str(w)); g.locator("[data-a=csend]").click(); g.wait_for_timeout(2500); K = g.locator(".dcard").last
        chk(f"{w}: waits in the review desk, closed", "កំពុងពិនិត្យរកមេរោគ" in K.inner_text() and K.get_attribute("href") is None); q = lambda: g.locator(".dqb").last; chk(f"{w}: while it runs: plain words, only «remove»", "ធ្វើបច្ចុប្បន្នភាពដោយខ្លួនឯង" in q().inner_text() and q().locator("[data-pm]").evaluate_all("l=>l.map(x=>x.dataset.pm)") == ["remove"]); g.screenshot(path=f"/tmp/doc-{w}-wait.png")
        scan(); g.wait_for_timeout(17500); chk(f"{w}: the desk shows the result by itself", "រកមិនឃើញមេរោគ" in q().inner_text() and "បានចប់" in g.inner_text("#toast")); g.reload(); g.wait_for_timeout(1500)
        if g.locator(".dcard").count() == 0: (g.locator("[data-a=bmore]").click() if not first else None); g.locator("[data-view=mod]:visible").first.click(); g.wait_for_timeout(1500)
        K = g.locator(".dcard").last; chk(f"{w}: after the check: pages, size, links, can be opened", "1 ទំព័រ" in K.inner_text() and "cdri.org.kh" in K.inner_text() and "/m/u" in (K.get_attribute("href") or ""), K.inner_text().replace(chr(10), " | ")); K.scroll_into_view_if_needed(); g.screenshot(path=f"/tmp/doc-{w}-queue.png")
        u = K.get_attribute("href").replace(LIVE, LOCAL); chk(f"{w}: the file opens for the editor", urllib.request.urlopen(u).read()[:5] == b"%PDF-")
        chk(f"{w}: private: «open and read», no «approve», no ban of himself", g.locator(".dqb").last.locator("a.dqo").count() == 1 and g.locator(".dqb [data-pm=approve], .dqb [data-pm=ban]").count() == 0); chk(f"{w}: no sideways scroll, no errors", g.evaluate("document.documentElement.scrollWidth<=innerWidth") and not e, str(e))
    k = json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + f"/api/upload?page={pid}&name=locked", data=SAMPLE["password"][0], headers={"Authorization": "Bearer " + ed, "Content-Type": "application/pdf"})))["key"]; pw = call("/api/posts", {"kind": "post", "text": "x", "as_page": pid, "media_key": k, "rights": True}, ed)["post"]["id"]; scan()
    g, e = page(ed, 360, 800, "/", None); g.locator("[data-a=bmore]").click(); g.locator("[data-view=mod]:visible").first.click(); g.wait_for_timeout(1500); D = g.locator(f"article[data-u='{pw}']"); chk("refused: the reason in Khmer, only «remove»", "មានពាក្យសម្ងាត់" in D.inner_text() and D.locator("[data-pm]").count() == 1); D.scroll_into_view_if_needed(); g.screenshot(path="/tmp/doc-refused.png")
    D.locator("[data-pm=remove]").click(); g.wait_for_timeout(1200); chk("removing a refused file is no warning for the Page", next(x for x in call("/api/me/pages", None, ed)["pages"] if x["id"] == pid)["strikes"] == 0 and not e, str(e))
    o, e = page(None, path="/", now=None); chk("readers see no document", o.locator(".dcard").count() == 0 and not e)
    r, e = page(reader, path="/", now=None); r.locator("[data-a=newpost]:visible").first.click(); r.wait_for_timeout(500); chk("a personal account has no PDF button", r.locator("[data-a=pickdoc]").count() == 0)
    r.set_input_files("#cFile", F("report.pdf", SAMPLE["clean"][0])); r.wait_for_timeout(500); chk("a personal account that chooses a PDF is told to paste the link", "ភ្ជាប់តំណ" in r.inner_text(".doce"))
    r.evaluate("toast('ខ្លី')"); r.wait_for_timeout(3500); k1 = r.evaluate("document.getElementById('toast').classList.contains('on')"); r.wait_for_timeout(1000); k2 = r.evaluate("document.getElementById('toast').classList.contains('on')"); r.evaluate("toast('ក'.repeat(90))"); r.wait_for_timeout(9000); k3 = r.evaluate("document.getElementById('toast').classList.contains('on')"); r.locator("#toast").click(); r.wait_for_timeout(300); k4 = r.evaluate("document.getElementById('toast').classList.contains('on')")
    chk("messages: a short one 4 s, a long one 10 s, a tap closes it", [k1, k2, k3, k4] == [True, False, True, False], str([k1, k2, k3, k4]))
    call("/api/mod/docs", {"live": True}, ed); q = [x for x in call("/api/mod", None, ed)["posts"] if x.get("media") and x["media"]["type"] == "doc"][-1]; call(f"/api/mod/{q['id']}", {"action": "approve"}, ed)
    o, e = page(None, 360, 800, "/", None); K = o.locator(".dcard"); chk("later, when open: readers see the card, without the editor's link list", K.count() == 1 and "cdri" not in K.inner_text() and not e, str(e)); K.scroll_into_view_if_needed(); o.screenshot(path="/tmp/doc-reader.png")
    call("/api/mod/docs", {"live": False}, ed); b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
