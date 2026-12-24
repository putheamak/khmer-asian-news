"""Read-only (24 Dec 17:10): what Facebook's post plugin page tells a server: gone or not, and the post's picture."""
import re, urllib.request, urllib.parse, json, html
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en"}), timeout=25).read().decode("utf8", "replace")
L = [d["link"] for d in json.loads(get("https://taprom.com/api/deals"))["deals"] if d["link"]]
F = [x["link"] for x in json.loads(get("https://taprom.com/api/feed"))["posts"] if "facebook.com" in (x.get("link") or "")]
L += [x for x in F if "/reel/" not in x][:4] + ["https://www.facebook.com/kptdaily.en/posts/pfbid02TtkpBiL2bQbG6bv3SLjKzeTN9W3d8o4QZUyLGmhFUQuVwS8uGyF", "https://www.facebook.com/FightClubbing/posts/pfbid02zhymnNZoMxSdv6Gbojd5szMMTFTuMkZbyaVQaht9ZijxuTvn"]
for l in L:
    if "facebook" not in l: print("LINK", l); continue
    try:
        h = get("https://www.facebook.com/plugins/post.php?show_text=true&width=500&href=" + urllib.parse.quote(l, safe=""))
        im = [html.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', h)]; bg = re.findall(r'scontent[^"\'\\ ]{20,}', h)
        print("LINK", l[:120], "| len", len(h), "| gone", "no longer available" in h, "| imgs", [x[:70] for x in im if "scontent" in x][:4], "| sizes", re.findall(r'<img[^>]+(?:width|height)="(\d+)"', h)[:6], "| scontent", len(bg))
        i = h.find("no longer available"); print("   ", re.sub(r"\s+", " ", h[max(0, i - 200):i + 80]) if i > 0 else "")
    except Exception as e: print("LINK", l[:120], "ERR", e)
