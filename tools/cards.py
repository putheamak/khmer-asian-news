"""Share cards (7 Dec 2026): one 1200×630 picture per story, so a link pasted on Facebook, Telegram, X…
shows a big preview with the Khmer headline (like a Facebook post card).

Two looks (Mak, 7 Dec): a story WITH a photo gets a photo card (photo full size, headline over it, like a
Facebook photo post); a story without a photo gets a text card (headline on the site's colours). Photos are only
the free-licence photos the site already shows (Unsplash/Pexels/Wikimedia…), with their credit on the card. No AI images.
Writes docs/cards/<id>.jpg for every story on the site (radar "r<key>", Bang Sport Daily "bsd-…"),
plus docs/cards/site.jpg for the home page and reader posts. Cards of stories that left the site are deleted.

Run: python tools/cards.py   (needs: pip install playwright && python -m playwright install --with-deps chromium)
"""
from __future__ import annotations

import html
import re
import json
import pathlib
import os
import sys
import tempfile
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "cards"
DESIGN = "taprom-3"   # 16 Dec 20:19: brand lockup តាព្រហ្ម / ខ្មែរ-អាស៊ី — was "taprom-2"   # 16 Dec: one template for all cards (same brand pill + Taprom logo, no slogan) — a new value redraws all cards

API = os.environ.get("CARDS_API", "https://khmerasian-api.putheamak.workers.dev")
TOP = {"economy": ("សេដ្ឋកិច្ច", "#0a2f9e", "Economy"), "invest": ("វិនិយោគ និងពាណិជ្ជកម្ម", "#13a36b", "Invest & trade"),
       "travel": ("ទេសចរណ៍", "#0b8fb0", "Travel SEA"), "useful": ("ការងារ និងព័ត៌មានមានប្រយោជន៍", "#b4560b", "Working abroad & useful"),
       "people": ("មនុស្ស និងវប្បធម៌", "#d81e3c", "People & culture"), "sport": ("កីឡា", "#c2410c", "Sport")}
# Khmer card = <id>.jpg, English card = <id>.en.jpg (a link copied on the English site shows the English card)
WORDS = {"km": {"tag": "ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ", "topic": "រូបភាពតំណាង", "place": "រូបភាពទីកន្លែង", "photo": "រូបភាព",
                "site": "ព័ត៌មានអាស៊ីអាគ្នេយ៍ ជាភាសាខ្មែរ — រឿងដែលប្រជាជនកម្ពុជាកំពុងនិយាយ ផ្ទៀងផ្ទាត់ជាមួយប្រភពច្រើន"},
         "en": {"tag": "News about Southeast Asia, from a Khmer perspective", "topic": "Illustration", "place": "Photo of the place",
                "photo": "Photo", "site": "Southeast Asia news, Khmer first — what Cambodians are talking about, checked against many sources"}}

# 16 Dec (Mak): the up-to-date Taprom compass "TR" logo on every card (was the old house drawing)
LOGO = ('<img class="logo" alt="" src="data:image/png;base64,'
        + __import__("base64").b64encode((DOCS / "icon-192.png").read_bytes()).decode() + '">')

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@500;700&family=Moul&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;font-family:'Kantumruy Pro',sans-serif;color:#fff;position:relative;
 background:BG;display:flex;flex-direction:column;padding:120px 72px 48px}
TOPCSS
.mid{flex:1;display:flex;align-items:center}
h1{font-weight:700;font-size:FSpx;line-height:1.55;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;
 text-shadow:0 2px 12px rgba(0,0,0,.18)}
.bot{display:flex;align-items:center;gap:16px;font-size:24px;font-weight:500}
.pill{background:rgba(255,255,255,.95);color:PC;padding:6px 22px;border-radius:999px;font-weight:700}
.line{position:absolute;left:0;right:0;bottom:0;height:8px;background:#d81e3c}
</style></head><body>
TOPHTML
<div class="mid"><h1>TITLE</h1></div>
<div class="bot">PILL</div><div class="line"></div>
</body></html>"""

# 16 Dec (Mak): ONE template for every card — the same brand pill top left (Taprom logo · ខ្មែរ-អាស៊ី | taprom.com)
TOPCSS = (".top{position:absolute;left:40px;top:34px;display:flex;align-items:center;gap:12px;background:rgba(10,47,158,.92);"
          "padding:8px 20px 8px 8px;border-radius:999px;color:#fff;font-family:'Kantumruy Pro',sans-serif}"
          ".top .logo{width:48px;height:48px;border-radius:12px;display:block}.brand{display:flex;flex-direction:column;align-items:center;line-height:1}"
          ".brand b{font-family:Moul,serif;font-weight:400;font-size:24px;line-height:1.4}.brand i{font-style:normal;font-weight:700;font-size:15px;margin-top:-2px}"
          ".dom{font-size:21px;font-weight:700;padding-left:14px;margin-left:2px;border-left:2px solid rgba(255,255,255,.55);letter-spacing:.3px}")
# 16 Dec 20:19 (Mak): brand lockup «តាព្រហ្ម» over «ខ្មែរ-អាស៊ី», as in his picture
TOPHTML = ('<div class="top">LOGO<span class="brand"><b>តាព្រហ្ម</b><i>ខ្មែរ-អាស៊ី</i></span>'
           '<span class="dom">taprom.com</span></div>')


def page(title: str, topic: str | None, lang: str = "km") -> str:
    name, colour, en = TOP.get(topic or "", ("", "#0a2f9e", ""))
    name = en if lang == "en" else name
    bg = ("linear-gradient(135deg,#7c2d12,#c2410c 55%,#ea580c)" if topic == "sport"
          else "linear-gradient(135deg,#0a2f9e,#1d3fb8 45%,#d81e3c)")
    n = len(title)
    fs, lines = (64, 3) if n <= 70 else (54, 4) if n <= 120 else (46, 5)
    pill = f'<span class="pill">{html.escape(name)}</span>' if name else ""
    return (PAGE.replace("TOPCSS", TOPCSS).replace("TOPHTML", TOPHTML).replace("BG", bg).replace("PC", colour).replace("FS", str(fs)).replace("LINES", str(lines))
            .replace("PILL", pill).replace("TITLE", html.escape(title))
            .replace("LOGO", LOGO))   # last: the logo's data contains letters like "PC", "FS", "BG"


PLAT = {"facebook": "Facebook", "tiktok": "TikTok", "instagram": "Instagram", "telegram": "Telegram", "bluesky": "Bluesky",
        "linkedin": "LinkedIn", "x": "X", "threads": "Threads", "whatsapp": "WhatsApp"}


# 26 Dec 16:24 (Mak, a LinkedIn post): "it should not be a shared card presented by Taprom, as it was posted originally from an account on LinkedIn".
# So: the network and the WRITER'S name first, the writer's own words, plain white; Taprom is only the small line at the bottom.
# 16:27 (Mak): the original goes back to its OWN network (the page's share buttons); from one network to ANOTHER every post uses this one template.
SOURCE_LOOK = {"facebook": "#0866ff", "tiktok": "#111111", "instagram": "#b8327c", "telegram": "#1b7fb3", "bluesky": "#0560d8", "linkedin": "#0a66c2",
               "x": "#111111", "threads": "#111111", "whatsapp": "#0f7a42"}
SRC_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@500;700&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;font-family:'Kantumruy Pro',sans-serif;color:#14181f;background:#fff;position:relative;display:flex;flex-direction:column;padding:52px 72px 40px;border-top:16px solid NC}
.net{display:flex;align-items:center;gap:18px;font-size:26px;color:#4d5564}.net b{background:NC;color:#fff;font-weight:700;padding:5px 22px 6px;border-radius:999px}
.who{font-weight:700;font-size:46px;line-height:1.4;margin-top:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mid{flex:1;display:flex;align-items:center;min-height:0}
.words{font-weight:500;font-size:FSpx;line-height:1.5;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.bot{border-top:2px solid #dfe3ea;padding-top:16px;font-size:23px;color:#4d5564;display:flex;justify-content:space-between}
</style></head><body><div class="net"><b>NET</b><span>LABEL</span></div>WHO
<div class="mid"><div class="words">WORDS</div></div><div class="bot"><span>READ</span><span>VIA</span></div></body></html>"""


UNREAD: set = set()
REDO = os.environ.get("CARDS_REDO") == "true"          # by hand: also the ones that cannot be read now


def source_page(words: str, plat: str, who: str, lang: str) -> str:
    words = words or (f"A post on {PLAT[plat]}" if lang == "en" else f"ការផុសនៅលើ {PLAT[plat]}")
    n = len(words)
    fs, lines = (54, 4) if n <= 90 else (46, 4) if n <= 170 else (40, 5)
    net, en = PLAT[plat], lang == "en"
    return (SRC_PAGE.replace("NC", SOURCE_LOOK[plat]).replace("NET", net).replace("LABEL", ("Original post by" if en else "ការផុសដើមរបស់") if who else ("Shared from " + net if en else "ចែករំលែកពី " + net))
            .replace("FS", str(fs)).replace("LINES", str(lines)).replace("READ", f"Posted on {net}" if en else f"ផុសនៅលើ {net}").replace("VIA", "Shared through taprom.com" if en else "ចែករំលែកតាម taprom.com")
            .replace("WHO", f'<div class="who">{html.escape(who)}</div>' if who else "").replace("WORDS", html.escape(words)))


def linkedin_words(link: str) -> tuple[str, str]:
    """(words, writer) of a public LinkedIn post, from LinkedIn's own embed — the same page our readers see. Words and name always belong to the same person."""
    m = re.search(r"(activity|share|ugcPost)(?:-|:|%3A)(\d{15,22})", link, re.I)
    kind = {"activity": "activity", "share": "share"}.get(m.group(1).lower(), "ugcPost")
    h = _get(f"https://www.linkedin.com/embed/feed/update/urn:li:{kind}:{m.group(2)}", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36")
    a = h[h.find("<article"):h.rfind("</article>")]
    strip = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<!--.*?-->", "", re.sub(r"<br\s*/?>", " ", x), flags=re.S)))).strip()
    names = [n for n in (strip(x) for x in re.findall(r'feed-actor-name"[^>]*>(.*?)</a>', a, re.S)) if n]
    words = [strip(x) for x in re.findall(r'<p[^>]*data-test-id="[^"]*commentary"[^>]*>(.*?)</p>', a, re.S)]
    if "feed-reshare-content" in a and "main-feed-activity-embed-card__commentary" not in a:      # re-shared without a word: the words are the first writer's
        return (words[0] if words else ""), (names[1] if len(names) > 1 else "")
    return (words[0] if words else ""), (names[0] if names else "")


def same_words(a: str, b: str) -> bool:
    k = lambda s: re.sub(r"[\W_]+", "", re.sub(r"#\S+", "", s)).lower()
    a, b = k(a), k(b)
    return not a or not b or a[:60] == b[:60] or a in b


def _get(url: str, ua: str = "facebookexternalhit/1.1") -> str:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "en"})
    return urllib.request.urlopen(req, timeout=15).read(600_000).decode("utf-8", "replace")


def _og(page_html: str, name: str) -> str:
    m = re.search(r'<meta[^>]+(?:property|name)=["\']' + name + r'["\'][^>]+content=["\']([^"\']*)', page_html, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']' + name + r'["\']', page_html, re.I)
    return html.unescape(m.group(1)).strip() if m else ""


COUNTS = re.compile(r"\b(views?|reactions?|shares?|comments?|likes?|plays?)\b", re.I)


def clean_who(title: str) -> str:
    """Facebook titles look like "638K views · 13K reactions | <words> | <page>": keep the page name only."""
    parts = [x.strip() for x in title.split("|")]
    had_counts = any(COUNTS.search(x) for x in parts)
    parts = [x for x in parts if x and not COUNTS.search(x)]
    if not parts or (had_counts and len(parts) < 2):
        return ""                                       # only counts and the post's own words: no name to show
    return parts[-1]


def sure_name(who: str, words: str) -> str:
    """A name only when it really looks like one: Facebook sometimes puts the post's own first words where the name should be."""
    k = lambda t: re.sub(r"[\W_]+", "", t).lower()
    return "" if not who or len(who) > 70 or "…" in who or who.endswith("...") or "#" in who or (k(words) and k(words).startswith(k(who)[:25]) and len(k(who)) > 12) else who


def original_words(link: str, platform: str) -> tuple[str, str]:
    """(words of the shared post, who posted it) — read from the original, words only, never its photo (9 Dec)."""
    try:
        if platform == "bluesky":
            m = re.search(r"bsky\.app/profile/([^/]+)/post/(\w+)", link)
            did = m.group(1)
            if not did.startswith("did:"):
                did = json.loads(_get("https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle=" + did))["did"]
            uri = f"at://{did}/app.bsky.feed.post/{m.group(2)}"
            post = json.loads(_get("https://public.api.bsky.app/xrpc/app.bsky.feed.getPosts?uris=" + urllib.parse.quote(uri, safe="")))["posts"][0]
            a = post.get("author") or {}
            return (post.get("record") or {}).get("text", ""), (a.get("displayName") or a.get("handle") or "")
        if platform == "linkedin":
            return linkedin_words(link)
        if platform == "x":                                   # X tells nothing to a page reader; its official oEmbed gives the words and the name
            j = json.loads(_get("https://publish.twitter.com/oembed?omit_script=1&url=" + urllib.parse.quote(link, safe="")))
            w = re.search(r"<p[^>]*>(.*?)</p>", j.get("html", ""), re.S)
            return html.unescape(re.sub(r"<[^>]+>", " ", w.group(1))).strip() if w else "", j.get("author_name", "")
        if platform == "tiktok":                              # official oEmbed: the caption and the name
            j = json.loads(_get(API + "/api/tt?url=" + urllib.parse.quote(link.split("?")[0], safe=""), "khmerasian-cards"))      # the post server already reads it
            return (j.get("title") or "").strip(), (j.get("author") or "").strip()
        pg = _get(link)
        words, title = _og(pg, "og:description") or _og(pg, "description"), _og(pg, "og:title")
        if re.match(r"\s*(log in|log into facebook|facebook|instagram|error)\b.{0,20}$", title, re.I):
            return "", ""                                     # a sign-in page, not the post
        if platform == "facebook" and not words:              # a reel without a description: its title holds the words, after the counts
            left = [x.strip() for x in title.split("|") if x.strip() and not COUNTS.search(x)]
            return (left[0] if left else ""), (sure_name(left[-1], left[0]) if len(left) > 1 else "")
        if platform in ("instagram", "threads"):              # "Name (@x) on Threads", "Name on Instagram: “caption”"
            m = re.match(r"(.{2,60}?)\s*(?:\(@[\w.]+\)\s*)?on (?:Instagram|Threads)\b", title)
            cap = re.search(r":\s*[\"“](.+?)[\"”]?\s*$", title, re.S) if platform == "instagram" else None
            return (cap.group(1) if cap else words), (m.group(1) if m else "")
        return words, sure_name(clean_who(title), words)
    except Exception as e:  # noqa: BLE001
        print("original not read:", link, e)
        return "", ""


PHOTO = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@500;700&family=Moul&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;font-family:'Kantumruy Pro',sans-serif;color:#fff;position:relative;background:#111}
img.ph{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,0) 22%,rgba(0,0,0,0) 38%,rgba(0,0,0,.78) 70%,rgba(0,0,0,.9) 100%)}
TOPCSS

.bot{position:absolute;left:56px;right:56px;bottom:34px}
.pill{display:inline-block;background:PC;color:#fff;padding:4px 18px;border-radius:999px;font-weight:700;font-size:22px;margin-bottom:12px}
h1{font-weight:700;font-size:FSpx;line-height:1.5;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;
 text-shadow:0 2px 10px rgba(0,0,0,.5)}
.cr{margin-top:10px;font-size:17px;opacity:.85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.line{position:absolute;left:0;right:0;bottom:0;height:8px;background:#d81e3c}
</style></head><body>
<img class="ph" src="SRC"><div class="shade"></div>
TOPHTML
<div class="bot">PILL<h1>TITLE</h1><div class="cr">CREDIT</div></div><div class="line"></div>
</body></html>"""


PHOTO = PHOTO.replace("TOPCSS", TOPCSS).replace("TOPHTML", TOPHTML)


def photo_page(title: str, topic: str | None, photo: dict, lang: str = "km") -> str:
    name, colour, en = TOP.get(topic or "", ("", "#0a2f9e", ""))
    name = en if lang == "en" else name
    src = photo["src"]
    if "images.unsplash.com" in src:                    # Unsplash: ask for a 1200-wide copy
        src = src.replace("&w=1080", "&w=1200")
    w = WORDS[lang]
    kind = {"topic": w["topic"], "place": w["place"]}.get(photo.get("kind"), w["photo"])
    who = " · ".join(x for x in (photo.get("author"), photo.get("site") or photo.get("licence")) if x)
    n = len(title)
    fs, lines = (52, 2) if n <= 80 else (44, 3)
    pill = f'<span class="pill">{html.escape(name)}</span><br>' if name else ""
    return (PHOTO.replace("PC", colour).replace("FS", str(fs)).replace("LINES", str(lines)).replace("SRC", html.escape(src))
            .replace("PILL", pill).replace("TITLE", html.escape(title))
            .replace("CREDIT", html.escape(f"{kind} · {who}" if who else kind)).replace("LOGO", LOGO))   # logo last


def editor_edits() -> dict:
    """Headlines the editor corrected by hand on the site (⋯ → edit): they win over the radar's own words."""
    try:
        req = urllib.request.Request(API + "/api/story-flags", headers={"User-Agent": "khmerasian-cards"})
        j = json.loads(urllib.request.urlopen(req, timeout=20).read())
        flags = {f.get("key"): f.get("state") for f in j.get("flags") or []}
        return {k: v for k, v in (j.get("edits") or {}).items() if flags.get(k) == "edited"}
    except Exception as e:  # noqa: BLE001
        print("editor edits not read:", e)
        return {}


VIDEO = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@700&family=Moul&display=block" rel="stylesheet"><style>
*{margin:0}body{width:1200px;height:630px;overflow:hidden;background:#000;position:relative}
video{position:absolute}#bg{inset:-40px;width:1280px;height:710px;object-fit:cover;filter:blur(28px) brightness(.55)}
#fg{inset:0;width:100%;height:100%;object-fit:contain}
.play{position:absolute;left:50%;top:50%;width:124px;height:124px;margin:-62px 0 0 -62px;border-radius:50%;background:rgba(0,0,0,.45);border:6px solid #fff;box-sizing:border-box}
.play:after{content:"";position:absolute;left:44px;top:28px;border-left:52px solid #fff;border-top:32px solid transparent;border-bottom:32px solid transparent}
TOPCSS

.line{position:absolute;left:0;right:0;bottom:0;height:8px;background:#d81e3c}
</style></head><body><video id="bg" muted playsinline preload="auto" src="SRC#t=1"></video><video id="fg" muted playsinline preload="auto" src="SRC#t=1"></video><div class="play"></div>
TOPHTML<div class="line"></div></body></html>"""


VIDEO = VIDEO.replace("TOPCSS", TOPCSS).replace("TOPHTML", TOPHTML)


def builtin_stories() -> dict:
    """The site's first hand-written stories (inside index.html: tourism, aon, wedding…)."""
    s = (DOCS / "index.html").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'\{id:"([\w-]+)",acc:"news",topic:"(\w+)"', s):
        chunk = s[m.end():m.end() + 20000]
        km = re.search(r'km:\{s:"([^"]*)",\s*h:"([^"]*)"', chunk)
        en = re.search(r'en:\{s:"([^"]*)",\s*h:"([^"]*)"', chunk)
        clean = lambda t: re.sub(r"^[^\w\u1780-\u17ff«(]+", "", t or "").strip()
        if km:
            out[m.group(1)] = {"topic": m.group(2), "km": {"t": clean(km.group(2)) or clean(km.group(1)), "d": clean(km.group(1))},
                               "en": {"t": clean(en.group(2)) if en else "", "d": clean(en.group(1)) if en else ""}}
    return out


# 20 Dec (Mak: a deleted post's card must be off GitHub): readers' cards (u<id>.jpg, u<id>.en.jpg) and the words of shared
# posts are sent to the post server (R2), never written into docs/ (the public git repository). The job signs its calls
# with HMAC(GH_DISPATCH_TOKEN, "cards-job"); without that secret, readers' cards are skipped (never written to git).
JOB_SECRET = os.environ.get("CARDS_JOB_SECRET", "")
def job_key() -> str:
    import hmac, hashlib
    return hmac.new(JOB_SECRET.encode(), b"cards-job", hashlib.sha256).hexdigest()
def job(method: str, path: str, data: bytes | None = None, ctype: str = "image/jpeg"):
    req = urllib.request.Request(API + "/api/job/cards" + path, data=data, method=method,
                                 headers={"X-Job-Key": job_key(), "User-Agent": "khmerasian-cards", "Content-Type": ctype})
    return json.loads(urllib.request.urlopen(req, timeout=30).read() or b"{}")
is_reader = lambda k: re.match(r"^u\d+(\.en)?$", k) is not None
READER_META: dict = {}

READERS_COMPLETE = True   # False when the post server could not be read to the end → no reader card is deleted this run


def reader_posts() -> list[dict]:
    """Readers' public posts (from the post server), ALL of them (20 Dec, audit B2: it stopped at 500, and a read error
    used to delete every reader's card)."""
    global READERS_COMPLETE
    posts, before, bid = [], "", ""
    for _ in range(200):
        try:
            q = f"?before={before}&bid={bid}" if before else ""
            req = urllib.request.Request(API + "/api/feed" + q, headers={"User-Agent": "khmerasian-cards"})
            j = json.loads(urllib.request.urlopen(req, timeout=25).read())
            page = j.get("posts") or []
        except Exception as e:  # noqa: BLE001
            print("feed not read — keeping every reader card this run:", e)
            READERS_COMPLETE = False
            return posts
        posts += page
        if not page or not j.get("more", len(page) >= 50):
            return posts
        before, bid = page[-1]["created"], page[-1]["id"]
    READERS_COMPLETE = False
    return posts


def wanted() -> dict[str, tuple[str, str | None, dict | None, str]]:
    """card file name -> (headline, topic, photo, language)"""
    out: dict = {}
    ed = editor_edits()

    def add(cid: str, key: str, km: str, en: str, topic, ph):
        e = ed.get(key) or {}
        km, en = e.get("tkm") or km, e.get("ten") or en
        if km or en:
            out[cid] = (km or en, topic, ph, "km")
            out[cid + ".en"] = (en or km, topic, ph, "en")

    radar = json.loads((DOCS / "radar.json").read_text(encoding="utf-8"))
    for s in radar.get("stories") or []:
        ph = s.get("photo") if (s.get("photo") or {}).get("src") else None
        add("r" + s["key"], s["key"], s.get("title_km") or "", s.get("title_en") or s.get("title") or "", (s.get("topics") or [None])[0], ph)
    try:
        sport = json.loads((DOCS / "sport.json").read_text(encoding="utf-8"))
        for s in sport.get("stories") or []:
            ph = s.get("photo") if (s.get("photo") or {}).get("src") else None
            add(s["key"], s["key"], s.get("title_km") or "", s.get("title_en") or "", "sport", ph)
    except FileNotFoundError:
        pass
    meta = {}
    for sid, b in builtin_stories().items():          # the first hand-written stories
        add(sid, sid, b["km"]["t"], b["en"]["t"], b["topic"], None)
        meta[sid] = b
    # Readers' posts (PREVIEW RULES in RULES.md): a video gets its frame with ▶, a words-only post gets a words card.
    # Uploaded photos and YouTube use their own picture (post server). Shared Facebook/Telegram/TikTok/Instagram/Bluesky
    # posts (Mak, 9 Dec): our words card with the post's words and "from <platform> · <who>" (never the original's photo).
    posts_meta = {}
    for p in reader_posts():
        link, plat = p.get("link") or "", p.get("platform") or ""
        if "bsky.app/profile/" in link:
            plat = "bluesky"
        if link and plat in PLAT and not p.get("media"):
            mine = re.sub(r"(^|\s)#[^\s#]+", " ", p.get("text") or "").strip()
            words, who = original_words(link, plat)
            if not words and not who:
                UNREAD.add(f"u{p['id']}")                      # not readable just now: a card that exists stays as it is
            words = re.sub(r"https?://\S+", "", words).strip()
            if not words and not who:                          # nothing readable: the reader's words, without any writer's name
                words = mine
            words = re.sub(r"^(?:#\S+\s*)+|(?:\s*#\S+)+$", "", words).strip() or words
            for lang, cid in (("km", f"u{p['id']}"), ("en", f"u{p['id']}.en")):
                out[cid] = (words[:400], p.get("topic"), {"source": plat, "who": who[:80], "from": f"{plat}|{who}", "src": ""}, lang)
            posts_meta[f"u{p['id']}"] = {"t": words[:300], "d": "" if not mine or (words and same_words(mine, words)) else mine[:300], "who": who[:80], "net": PLAT[plat],
                                         "km": f"ចែករំលែកពី {PLAT[plat]}", "en": f"Shared from {PLAT[plat]}"}
            continue
        m, social = p.get("media"), p.get("link") and (p.get("platform") in ("facebook", "tiktok", "instagram", "telegram", "youtube") or "bsky.app/profile/" in (p.get("link") or ""))
        cid = f"u{p['id']}"
        if m and m.get("type") == "video":
            url = m["url"] if m["url"].startswith("http") else API + m["url"]
            out[cid] = ("", p.get("topic"), {"src": url, "video": True}, "km")
        elif not m and not social:
            words = re.sub(r"(^|\s)#[^\s#]+", " ", p.get("text") or "").strip() or (p.get("lc") or {}).get("t") or (p.get("user") or {}).get("name", "")
            out[cid] = (words, p.get("topic"), None, "km")
    READER_META.update(posts_meta)                     # 20 Dec: goes to the post server with the card, not to docs/
    (OUT / "posts.json").unlink(missing_ok=True)
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=0), encoding="utf-8")
    out["site"] = (WORDS["km"]["site"], None, None, "km")
    out["site.en"] = (WORDS["en"]["site"], None, None, "en")
    return out


def send_reader(k: str, path: Path, rsig: dict) -> None:
    """A reader's card goes to the post server (R2); nothing stays in docs/."""
    if not is_reader(k):
        return
    try:
        meta = READER_META.get(k.split(".")[0])
        q = "?sig=" + urllib.parse.quote(rsig[k]) + ("&meta=" + urllib.parse.quote(json.dumps(meta, ensure_ascii=False)) if meta else "")
        job("PUT", "/" + k + q, path.read_bytes())
    except Exception as e:  # noqa: BLE001
        print("reader card not sent", k, e)
    finally:
        path.unlink(missing_ok=True)


def main() -> int:
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    want = wanted()
    for f in OUT.glob("*.jpg"):                       # stories that left the site; readers' cards never stay in docs/ (20 Dec)
        if f.stem not in want or is_reader(f.stem):
            f.unlink()
    readers = {k: v for k, v in want.items() if is_reader(k)}
    want = {k: v for k, v in want.items() if not is_reader(k)}
    idx_file = OUT / "index.json"                      # what each card shows; a changed headline/photo = new card
    try:
        idx = json.loads(idx_file.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        idx = {}
    idx = {k: v for k, v in idx.items() if not is_reader(k)}   # readers' words never in docs/cards/index.json (20 Dec)
    sig = {k: f"{DESIGN}|{t}|{(ph or {}).get('src', '')}{(ph or {}).get('from', '')}" for k, (t, _, ph, _l) in want.items()}
    todo = {k: v for k, v in want.items() if not (OUT / f"{k}.jpg").exists() or idx.get(k) != sig[k]}
    # readers' cards: compare with what the post server has (sig = a hash, no words)
    import hashlib
    rsig = {k: hashlib.sha256(f"{DESIGN}|{t}|{(ph or {}).get('src', '')}{(ph or {}).get('from', '')}".encode()).hexdigest()[:40]
            for k, (t, _, ph, _l) in readers.items()}
    rtodo: dict = {}
    if JOB_SECRET:
        try:
            have = job("GET", "").get("cards") or {}
            rtodo = {k: v for k, v in readers.items() if have.get(k) != rsig[k] and (REDO or not (k in have and k.split(".")[0] in UNREAD))}
            if READERS_COMPLETE:                       # posts no longer public (deleted, removed, banned): card deleted
                for k in have:
                    if k not in readers:
                        job("DELETE", "/" + k)
                        print("reader card deleted:", k)
        except Exception as e:  # noqa: BLE001
            print("post server cards not reachable — readers' cards wait for the next run:", e)
            rtodo = {}
    else:
        print("CARDS_JOB_SECRET not set: readers' cards are not made (they are never written to git)")
    print(f"cards: {len(want)} wanted, {len(todo)} to make; readers' cards {len(readers)}, {len(rtodo)} to send")
    if not todo and not rtodo:
        idx_file.write_text(json.dumps({k: idx[k] for k in want if k in idx}, ensure_ascii=False, indent=0), encoding="utf-8")
        return 0
    TMP = Path(tempfile.mkdtemp())
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for k, (title, topic, ph, lang) in {**todo, **rtodo}.items():
            dest = (TMP if k in rtodo else OUT) / f"{k}.jpg"
            if ph and ph.get("video"):                   # a reader's video: its own frame, no words (Mak, 7 Dec)
                try:
                    pg.set_content(VIDEO.replace("SRC", html.escape(ph["src"])).replace("LOGO", LOGO), wait_until="load", timeout=60000)
                    pg.wait_for_function("[...document.querySelectorAll('video')].every(v=>v.readyState>=2)", timeout=60000)
                    pg.wait_for_timeout(500)
                    pg.screenshot(path=str(dest), type="jpeg", quality=84)
                except Exception as e:  # noqa: BLE001
                    print("video card", k, e)
                    sig.pop(k, None)                       # try again next run
                    continue
                send_reader(k, dest, rsig)
                continue
            try:
                if ph and ph.get("source"):
                    pg.set_content(source_page(title, ph["source"], ph["who"], lang), wait_until="networkidle", timeout=30000)
                    ph = None
                else:
                    pg.set_content(photo_page(title, topic, ph, lang) if ph else page(title, topic, lang), wait_until="networkidle", timeout=30000)
                if ph and not pg.evaluate("(()=>{const i=document.querySelector('img.ph');return i.complete&&i.naturalWidth>0})()"):
                    pg.set_content(page(title, topic, lang), wait_until="networkidle")      # photo would not load: text card
            except Exception as e:  # noqa: BLE001
                print("card", k, e)
                pg.set_content(page(title, topic, lang), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(dest), type="jpeg", quality=82)
            send_reader(k, dest, rsig)
        b.close()
    idx_file.write_text(json.dumps({k: sig[k] for k in want if k in sig}, ensure_ascii=False, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
