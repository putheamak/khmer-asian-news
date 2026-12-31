"""31 Dec (Mak): the Desk (docs/desk/) as a helper and as the editor. Needs tools/local/start_server.sh. Run: python3 tools/local/check_desk.py docs"""
import sys, os, threading, http.server, functools, json, hashlib, hmac, time, urllib.request
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    return json.load(urllib.request.urlopen(urllib.request.Request(LOCAL + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method="POST" if body is not None else "GET")))
def sign(tg, name):
    d = {"id": str(tg), "first_name": name, "username": "u" + str(tg), "auth_date": str(int(time.time()))}
    c = "\n".join(f"{k}={d[k]}" for k in sorted(d)); d["hash"] = hmac.new(hashlib.sha256(b"123456:TESTTOKEN").digest(), c.encode(), hashlib.sha256).hexdigest()
    tk = call("/api/auth/telegram", d)["token"]; call("/api/me/adult", {"adult": True}, tk); return tk
R = int(time.time()) % 90000; HT = 880000 + R; ed = sign(1001, "Mak"); hp = sign(HT, "Sokha"); rd = sign(HT + 100000, "Reader")
J = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/opps_fixture.json")); J["items"].append({**J["items"][0], "id": f"opp-new-{R}", "title": f"Robot call {R}", "title_km": f"ពីម៉ាស៊ីន {R}", "closes": "2027-02-20T17:00:00+07:00", "deadline": "2027-02-20"}); J["items"][-1].pop("public", None)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else "")); ok or fails.append(label)
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(token, w=412, h=915, path="/desk/", lang="km"):
        ctx = b.new_context(viewport={"width": w, "height": h}); g = ctx.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        def route(r):
            u = r.request.url
            if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
            if "/opportunities.json" in u: return r.fulfill(json=J)
            return r.continue_() if u.startswith("http://localhost:8000") else r.abort()
        g.route("**/*", route)
        g.add_init_script(f"try{{if(!localStorage.getItem('kan2'))localStorage.setItem('kan2',JSON.stringify({{lang:'{lang}'}}));" + (f"localStorage.setItem('kan_session',{json.dumps(token)})" if token else "") + "}catch(e){}")
        g.goto("http://localhost:8000" + path, wait_until="load"); g.wait_for_timeout(1500); return g, errs
    txt = lambda g: g.inner_text("main"); fits = lambda g: g.evaluate("document.documentElement.scrollWidth<=innerWidth")
    g, e = page(None); chk("no sign-in: asked to sign in", "ចូលគណនី" in txt(g) and not g.is_visible("nav"))
    g, e = page(rd); chk("an ordinary member: closed", "អ្នកជួយប៉ុណ្ណោះ" in txt(g))
    # the editor names a helper
    g, e = page(ed, path="/desk/#people"); g.fill("[name=u]", "@nobody-x"); g.click("#pf .pri"); g.wait_for_timeout(700); chk("unknown helper: said in plain words", "រកមិនឃើញឈ្មោះ" in g.inner_text("#toast"))
    g.fill("[name=u]", f"@u{HT}"); g.click("#pf .pri"); g.wait_for_timeout(1200); chk("helper added", "Sokha" in txt(g)); chk("editor: no page errors", not e, str(e))
    # the helper writes a new one on a small phone
    h, he = page(hp, 360, 740); chk("helper: two tabs only, no moderation", h.locator("nav a").count() == 2 and "ការត្រួតពិនិត្យ (" not in txt(h))
    h.click("text=បន្ថែមឱកាសថ្មី"); h.wait_for_timeout(300); h.click("[data-a=go]"); h.wait_for_timeout(300)
    chk("empty form: every missing place is marked in red", h.locator(".f.bad").count() == 8, str(h.locator(".f.bad").count()))
    chk("helper has «send», not «publish»", "ផ្ញើឱ្យពិនិត្យ" in h.inner_text(".bar") and "ផ្សាយ" not in h.inner_text(".bar"))
    V = {"url": "https://www.facebook.com/x", "org": "អង្គការសាកល្បង", "title": f"Village fund {R}", "title_km": f"មូលនិធិភូមិ {R}", "date": "2027-03-15", "who_km": "សហគមន៍", "amount_km": "៥,០០០ ដុល្លារ", "amount_en": "USD 6,000", "sum_km": "ជំនួយសម្រាប់ភូមិ។ <b>ដាក់ពាក្យ</b> តាមអ៊ីនធឺណិត។"}
    for k, v in V.items(): h.fill(f"[name={k}]", v)
    h.wait_for_timeout(600); w = h.inner_text("#wn"); chk("warnings: social link, different numbers", "បណ្តាញសង្គម" in w and "មិនដូចគ្នា" in w, w[:150].replace("\n", " "))
    pv = h.inner_text("#pv"); chk("preview like readers see it, text stays text", "ថ្ងៃទី១៥ ខែមីនា ឆ្នាំ២០២៧" in pv and "<b>" in pv)
    chk("phone: fits, targets big enough", fits(h) and h.evaluate("[...document.querySelectorAll('button,nav a,.btn,input:not([type=radio]),select')].filter(x=>x.offsetParent).every(x=>x.getBoundingClientRect().height>=43.5)")); h.screenshot(path="/tmp/desk-form.png")
    h.reload(); h.wait_for_timeout(1500); chk("closed by mistake: the text is offered again", h.locator("#un").count() == 1); h.click("[data-a=rest]"); h.wait_for_timeout(300); chk("…and comes back", h.input_value("[name=title]") == V["title"] and h.input_value("[name=date]") == V["date"])
    h.click("[data-l=en]"); h.wait_for_timeout(300); chk("changing language keeps the text", h.input_value("[name=org]") == V["org"] and "Send for checking" in h.inner_text(".bar")); h.click("[data-l=km]")
    h.fill("[name=url]", "https://example.org/fund"); h.fill("[name=amount_en]", "USD 5,000"); h.click("[data-a=draft]"); h.wait_for_timeout(1500); chk("draft saved, own address", "#opp/opp-d" in h.url and "រក្សាទុក" in h.inner_text("#toast"), h.url)
    NID = h.url.split("#opp/")[1]; h.click("[data-a=go]"); h.wait_for_timeout(1500); chk("sent", "បានផ្ញើ" in txt(h) and h.url.endswith("#opp")); chk("helper: no errors", not he, str(he))
    o, oe = page(rd, path="/opportunities/"); chk("readers see nothing yet", V["title_km"] not in o.inner_text("#list") and f"ពីម៉ាស៊ីន {R}" not in o.inner_text("#list"))
    # the editor: home, sends back, publishes
    g, e = page(ed); chk("editor's home: what waits, the robots", "អ្នកជួយបានផ្ញើមក" in txt(g) and "ដំណើរការ" in txt(g) or "យឺត" in txt(g)); g.wait_for_timeout(500); g.screenshot(path="/tmp/desk-home.png", full_page=True); chk("home fits", fits(g))
    g.goto("http://localhost:8000/desk/#opp/" + NID); g.wait_for_timeout(1500); g.fill("#bn", "សូមដាក់ឈ្មោះអង្គការពេញ"); g.click("[data-a=back]"); g.wait_for_timeout(1300)
    h.goto("http://localhost:8000/desk/#opp/" + NID); h.reload(); h.wait_for_timeout(1500); chk("helper reads the editor's note", "សូមដាក់ឈ្មោះអង្គការពេញ" in txt(h)); h.fill("[name=org]", "អង្គការសាកល្បង ពេញ"); h.click("[data-a=go]"); h.wait_for_timeout(1300)
    g.goto("http://localhost:8000/desk/#opp/" + NID); g.reload(); g.wait_for_timeout(1500); g.click("[data-a=go]"); g.wait_for_timeout(400); chk("publish asks once more", "ចុចម្ដងទៀត" in g.inner_text(".bar") and any(x["id"] == NID for x in call("/api/desk", None, ed)["drafts"]))
    g.click("[data-a=go]"); g.wait_for_timeout(1500); chk("published", "បានផ្សាយ" in g.inner_text("#toast"))
    o, oe = page(rd, path="/opportunities/"); c = o.locator("#" + NID); chk("readers see it on Opportunities", c.count() == 1 and "អង្គការសាកល្បង ពេញ" in c.inner_text() and "AI" not in c.inner_text() and "<b>" in c.inner_text(), str(oe))
    o.click("[data-l=en]"); o.wait_for_timeout(300); chk("English reader: Khmer text where no English", "ជំនួយសម្រាប់ភូមិ" in c.inner_text() and "undefined" not in c.inner_text() and "USD 5,000" in c.inner_text())
    m, me_ = page(rd, path="/"); m.wait_for_timeout(1500); chk("main page still draws its box", m.locator(".oppbox,.opps,section").count() > 0 and not me_, str(me_))
    # a call of the daily search: change one thing, publish; the rest still follows the file
    RID = f"opp-new-{R}"; g.goto("http://localhost:8000/desk/#opp/" + RID); g.reload(); g.wait_for_timeout(1500); g.fill("[name=amount_km]", V["amount_km"]); g.click("[data-a=go]"); g.wait_for_timeout(200); g.click("[data-a=go]"); g.wait_for_timeout(1500)
    it = next((x for x in call("/api/desk", None, ed)["items"] if x["id"] == RID), None); chk("only the changed field is kept", it and sorted(it["data"]) == ["amount_km", "checked", "hand"], str(it and it["data"]))
    J["items"][-1]["who_km"] = "ថ្មីពីម៉ាស៊ីន"; o, _ = page(rd, path="/opportunities/"); s = o.inner_text("#" + RID); chk("the file's later correction and the person's text are both shown", "ថ្មីពីម៉ាស៊ីន" in s and "៥,០០០" in s)
    # undo from the history
    g.goto("http://localhost:8000/desk/#log"); g.wait_for_timeout(900); g.screenshot(path="/tmp/desk-log.png"); u = g.locator("[data-a=undo]").first; u.click(); g.wait_for_timeout(200); g.locator("[data-a=undo]").first.click(); g.wait_for_timeout(1400)
    chk("undo", "ដូចមុន" in g.inner_text("#toast") and not any(x["id"] == RID for x in call("/api/opps")["desk"])); o, _ = page(rd, path="/opportunities/"); chk("readers: the call waits again", o.locator("#" + RID).count() == 0)
    # hide
    g.goto("http://localhost:8000/desk/#opp/" + NID); g.wait_for_timeout(700); g.click("[data-a=hide]"); g.wait_for_timeout(200); g.click("[data-a=hide]"); g.wait_for_timeout(1300); chk("hidden, can be shown again", g.locator("[data-a=show]").count() == 1); o, _ = page(rd, path="/opportunities/"); chk("readers: gone", o.locator("#" + NID).count() == 0)
    chk("editor: no errors", not e, str(e))
    for w_, h_ in ((320, 640), (820, 1180), (1440, 900)):
        for hs in ("home", "opp", "opp/" + NID, "log", "people"):
            for lg in ("km", "en"):
                g, e = page(ed, w_, h_, "/desk/#" + hs, lg)
                if not fits(g) or e or "undefined" in txt(g): chk(f"{w_} {hs} {lg}", False, str(e) + str(fits(g)))
        chk(f"{w_}: all pages fit in both languages", True)
    g, e = page(ed, 1440, 900, "/desk/#opp", "en"); g.screenshot(path="/tmp/desk-list.png")
    m, _ = page(ed, 1440, 900, "/"); chk("menu: Desk for the editor", m.locator("#navItems a[href='/desk/']").count() == 1); m, _ = page(rd, 1440, 900, "/"); chk("menu: not for readers", m.locator("a[href='/desk/']").count() == 0)
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}"); sys.exit(bool(fails))
