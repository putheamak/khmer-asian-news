"""Read-only (30 Dec, Mak: a person's Facebook post that shares a video): what Facebook's post frame shows for live posts.
Prints for each Facebook post on Taprom: is it a person's / Page's post address, the words, and whether another post is inside it.
Also reads one website card (WORDS = address) the way the server does. Run: workflow "Facebook box probe", video = fb-person"""
import html, json, os, re, subprocess, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en"}), timeout=25).read().decode("utf8", "replace")
F, before = [], ""
for _ in range(5):
    d = json.loads(get("https://taprom.com/api/feed" + before)); F += d["posts"]
    if not d.get("more"): break
    before = f"?before={d['posts'][-1]['created']}&bid={d['posts'][-1]['id']}"
fb = [p for p in F if p.get("platform") == "facebook"]
print("POSTS", len(F), "facebook", len(fb), "| Metuk:", [(p["id"], p["link"]) for p in F if "Metuk" in (p.get("text") or "")])
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 520, "height": 900}); os.makedirs("fbp", exist_ok=True)
    for p in [x for x in fb if not re.search(r"/reel/|/videos?/|fb\.watch|/watch", x["link"])][:24]:
        try:
            pg.goto("https://www.facebook.com/plugins/post.php?show_text=true&width=500&href=" + urllib.parse.quote(p["link"], safe=""), wait_until="load", timeout=30000); pg.wait_for_timeout(1500)
            t = re.sub(r"\s+", " ", pg.inner_text("body")); names = pg.locator("a[href*='facebook.com']").evaluate_all("l=>[...new Set(l.filter(x=>x.innerText.trim().length>2&&x.innerText.length<50).map(x=>x.innerText.trim()))].slice(0,5)")
            print("FBP", p["id"], p["link"][24:75], "| height", pg.evaluate("document.body.scrollHeight"), "| imgs", pg.locator("img").count(), "|", names, "|", t[:200])
        except Exception as e: print("FBP", p["id"], "ERR", str(e)[:120])
    b.close()
for u in [x for x in os.environ.get("WORDS", "").split(",") if x]:
    print("CARD", subprocess.run(["node", "--input-type=module", "-e", f'import {{linkCard}} from "./server/src/linkcard.js"; console.log(JSON.stringify(await linkCard({json.dumps(u.strip())})))'], capture_output=True, text=True, timeout=60).stdout.strip()[:420], "|", u)
    try:
        r = urllib.request.urlopen(urllib.request.Request(u.strip(), headers={"User-Agent": UA}), timeout=25); print("HTTP", r.status, r.headers.get("Content-Type"), r.geturl()[:200])
    except Exception as e: print("HTTP", e, u)
