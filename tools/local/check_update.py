"""1 Jan 2027 (Mak): a new version changes only the device where the button is pressed; music is never interrupted. Run: python3 tools/local/check_update.py docs"""
import functools, http.server, json, shutil, sys, tempfile, threading
from playwright.sync_api import sync_playwright
D = tempfile.mkdtemp() + "/d"; shutil.copytree(sys.argv[1], D)
SRC = open(D + "/index.html").read()
def publish(v):
    open(D + "/index.html", "w").write(SRC.replace('const BUILD="__BUILD__"', f'const BUILD="{v}"')); json.dump({"v": v}, open(D + "/version.json", "w"))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
SONGS = json.load(open(D + "/songs.json"))["songs"]; fails = []
def chk(l, got, want):
    print(f"{l}: {got}" + ("" if got == want else f"   <-- want {want}")); got == want or fails.append(l)
def route(r):
    u = r.request.url
    if u.startswith("http://localhost:8000"): r.continue_()
    elif "/api/bayon" in u: r.fulfill(status=200, headers={"access-control-allow-origin": "http://localhost:8000", "access-control-allow-credentials": "true"}, content_type="application/json", body=json.dumps({"show": [s["id"] for s in SONGS], "hide": []}))
    elif "nocookie" in u: r.fulfill(status=200, content_type="text/html", body="player")
    else: r.abort()
with sync_playwright() as p:
    b = p.chromium.launch(); publish("aaaaaaa1")
    def dev(w, h):
        pg = b.new_context(viewport={"width": w, "height": h}, service_workers="block").new_page(); pg.route("**/*", route); pg.goto("http://localhost:8000/"); pg.wait_for_timeout(9000); pg.evaluate("window.MARK=1"); return pg
    pc, ph, idle = dev(1366, 768), dev(390, 844), dev(1366, 768); same = lambda pg: pg.evaluate("window.MARK===1")
    pc.click("#mus .musn"); pc.wait_for_timeout(500); publish("bbbbbbb2")
    for pg in (pc, ph, idle): pg.evaluate("dispatchEvent(new Event('focus'))")
    pc.wait_for_timeout(1500); ph.screenshot(path="/tmp/upd.png")
    chk("button on all three", [pg.locator("#updPill").count() for pg in (pc, ph, idle)], [1, 1, 1])
    ph.click("#updPill button"); ph.wait_for_timeout(4000); chk("phone pressed: phone has the new version", (same(ph), "bbbbbbb2" in ph.content()), (False, True))
    for pg in (pc, idle):
        pg.evaluate("dispatchEvent(new Event('focus'));document.dispatchEvent(new Event('visibilitychange'))"); pg.evaluate("document.querySelector('[data-view=talk]').click()")
    idle.wait_for_timeout(45000)
    chk("computer with music: same page, still playing", (same(pc), pc.locator("#mus iframe").count()), (True, 1)); chk("idle computer: same page", same(idle), True)
    idle.click("#updPill button+button"); idle.wait_for_timeout(21000); chk("✕ hides it", (idle.locator("#updPill").count(), same(idle)), (0, True))
    nw = dev(1366, 768); chk("a page opened now is new, no button", ("bbbbbbb2" in nw.content(), nw.locator("#updPill").count()), (True, 0)); b.close()
srv.shutdown(); print("FAIL " + ", ".join(fails) if fails else "OK"); sys.exit(bool(fails))
