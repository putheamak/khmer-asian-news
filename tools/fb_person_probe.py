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
for p in [x for x in fb if not re.search(r"/reel/|/videos?/|fb\.watch|/watch", x["link"])][:40]:
    try:
        h = get("https://www.facebook.com/plugins/post.php?show_text=true&width=500&href=" + urllib.parse.quote(p["link"], safe=""))
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", h))))
        who = re.findall(r'<a[^>]+href="https://www\.facebook\.com/([^"?/]+)[^"]*"[^>]*>(?:<span[^>]*>)?([^<]{3,60})<', h)
        print("FBP", p["id"], "gone" if "no longer available" in h else "shown", "| names", list(dict.fromkeys(w[1] for w in who))[:4], "|", t[:170])
    except Exception as e: print("FBP", p["id"], "ERR", e)
for u in [x for x in os.environ.get("WORDS", "").split(",") if x]:
    print("CARD", subprocess.run(["node", "--input-type=module", "-e", f'import {{linkCard}} from "./server/src/linkcard.js"; console.log(JSON.stringify(await linkCard({json.dumps(u.strip())})))'], capture_output=True, text=True, timeout=60).stdout.strip()[:420], "|", u)
