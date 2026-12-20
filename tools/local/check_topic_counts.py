"""20 Dec (Mak): «ព័ត៌មានតាមប្រធានបទ» must show the full numbers at once (not grow as each topic is opened), and the letter
in each box follows the language (Khmer letter on the Khmer site, English letter on the English site).
Needs the local post server (see check_reader_paging.py) with more than 50 reader posts.
Run: python3 tools/local/check_topic_counts.py docs"""
import sys, threading, http.server, functools, json, urllib.request, collections, re
from playwright.sync_api import sync_playwright
DOCS = sys.argv[1]; LOCAL = "http://localhost:8787"; LIVE = "https://khmerasian-api.putheamak.workers.dev"
BUILTIN = ("economy", "invest", "travel", "useful", "people", "sport")
# expected: every radar story (new + old), every Bang Sport Daily brief, every public reader post (server count)
exp = collections.Counter()
for f in ("radar-new.json", "radar-old.json"):
    for o in json.load(open(f"{DOCS}/{f}"))["stories"]:
        exp[next((t for t in (o.get("topics") or []) if t in BUILTIN), "economy")] += 1
exp["sport"] += len(json.load(open(f"{DOCS}/sport.json")).get("stories") or [])
srv = json.load(urllib.request.urlopen(LOCAL + "/api/topics"))
for k, n in srv["counts"].items(): exp[k] += n
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv_h = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=DOCS)); threading.Thread(target=srv_h.serve_forever, daemon=True).start()
fails = []
def chk(label, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + label + (f"  {extra}" if extra else ""))
    if not ok: fails.append(label)
KM = re.compile(r"[\u1780-\u17FF]"); LAT = re.compile(r"[A-Z]")
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1366, "height": 900}, service_workers="block"); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    def route(r):
        u = r.request.url
        if u.startswith(LIVE): return r.fulfill(response=r.fetch(url=LOCAL + u[len(LIVE):]))
        if u.startswith("http://localhost:8000"): return r.continue_()
        return r.abort()
    pg.route("**/*", route)
    pg.goto("http://localhost:8000/index.html", wait_until="load"); pg.wait_for_timeout(3000)
    read = lambda: pg.evaluate("""()=>[...document.querySelectorAll('#feedList .fd')].map(b=>({k:b.dataset.topic,l:b.querySelector('i').textContent,
        n:+(b.querySelector('small').textContent.match(/\\d+/)||[0])[0]}))""")
    first = read()
    got = {x["k"]: x["n"] for x in first}
    bad = {k: (got.get(k), exp[k]) for k in set(exp) | set(got) if got.get(k, 0) != exp.get(k, 0) and k in got}
    chk("counts right at once (before any topic is opened, old stories not loaded)", not bad and bool(got), bad or got)
    chk("old radar stories really not loaded yet", pg.evaluate("()=>document.querySelectorAll('#col article').length") < 60)
    built = [x for x in first if x["k"] in BUILTIN]
    chk("Khmer site: Khmer letters in the built-in topics' boxes", all(KM.match(x["l"]) for x in built), [x["l"] for x in built])
    pg.click(".lang [data-lang=en]"); pg.wait_for_timeout(800)
    en = read(); built = [x for x in en if x["k"] in BUILTIN]
    chk("English site: English letters in the built-in topics' boxes", all(LAT.match(x["l"]) for x in built), [x["l"] for x in built])
    chk("same numbers in English", {x["k"]: x["n"] for x in en} == got)
    # 20 Dec: members' topics in the reader's language (name translated automatically / set by the editor)
    names = {x["id"]: x for x in srv["topics"]}
    lab = pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('#feedList .fd')].map(b=>[b.dataset.topic,b.querySelector('span').childNodes[0].textContent.trim()]))")
    mem = [x for x in en if x["k"] in names and names[x["k"]]["name_en"] != names[x["k"]]["name_km"]]
    chk("English site: members' topics show their English name and letter", bool(mem) and all(lab[x["k"]] == names[x["k"]]["name_en"] and LAT.match(x["l"]) for x in mem),
        [(lab[x["k"]], x["l"]) for x in mem])
    pg.click(".lang [data-lang=km]"); pg.wait_for_timeout(500)
    km = read(); labk = pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('#feedList .fd')].map(b=>[b.dataset.topic,b.querySelector('span').childNodes[0].textContent.trim()]))")
    memk = [x for x in km if x["k"] in names and names[x["k"]]["name_en"] != names[x["k"]]["name_km"]]
    chk("Khmer site: members' topics show their Khmer name and letter", all(labk[x["k"]] == names[x["k"]]["name_km"] and KM.match(x["l"]) for x in memk),
        [(labk[x["k"]], x["l"]) for x in memk])
    # open every topic (loads everything) → the numbers must not change
    for k in list(got):
        pg.evaluate(f"()=>document.querySelector('#feedList [data-topic={k}]').click()"); pg.wait_for_timeout(1200)
        pg.evaluate("()=>scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(800)
    after = {x["k"]: x["n"] for x in read()}
    chk("after opening every topic the numbers stay the same", after == got, {k: (got[k], after.get(k)) for k in got if after.get(k) != got[k]})
    chk("no page errors", not errs, errs[:3])
    b.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(1 if fails else 0)
