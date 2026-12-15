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
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "cards"
DESIGN = "taprom-1"   # 15 Dec: taprom.com on every card (photo, words, video) — a new value redraws all cards

API = os.environ.get("CARDS_API", "https://khmerasian-api.putheamak.workers.dev")
TOP = {"economy": ("សេដ្ឋកិច្ច", "#0a2f9e", "Economy"), "invest": ("វិនិយោគ និងពាណិជ្ជកម្ម", "#13a36b", "Invest & trade"),
       "travel": ("ទេសចរណ៍", "#0b8fb0", "Travel SEA"), "useful": ("ការងារ និងព័ត៌មានមានប្រយោជន៍", "#b4560b", "Working abroad & useful"),
       "people": ("មនុស្ស និងវប្បធម៌", "#d81e3c", "People & culture"), "sport": ("កីឡា", "#c2410c", "Sport")}
# Khmer card = <id>.jpg, English card = <id>.en.jpg (a link copied on the English site shows the English card)
WORDS = {"km": {"tag": "ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ", "topic": "រូបភាពតំណាង", "place": "រូបភាពទីកន្លែង", "photo": "រូបភាព",
                "site": "ព័ត៌មានអាស៊ីអាគ្នេយ៍ ជាភាសាខ្មែរ — រឿងដែលប្រជាជនកម្ពុជាកំពុងនិយាយ ផ្ទៀងផ្ទាត់ជាមួយប្រភពច្រើន"},
         "en": {"tag": "News about Southeast Asia, from a Khmer perspective", "topic": "Illustration", "place": "Photo of the place",
                "photo": "Photo", "site": "Southeast Asia news, Khmer first — what Cambodians are talking about, checked against many sources"}}

LOGO = ('<svg viewBox="0 0 44 44" width="76" height="76"><circle cx="22" cy="22" r="22" fill="#fff"/>'
        '<path d="M10 31h24M13 31V21l9-8 9 8v10M18 31v-6h8v6M22 13V8" stroke="#0a2f9e" stroke-width="2.4" fill="none" '
        'stroke-linejoin="round" stroke-linecap="round"/><rect x="10" y="33" width="24" height="3" rx="1" fill="#d81e3c"/></svg>')

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@500;700&family=Moul&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;font-family:'Kantumruy Pro',sans-serif;color:#fff;
 background:BG;display:flex;flex-direction:column;padding:56px 72px 48px}
.top{display:flex;align-items:center;gap:20px}
.brand{font-family:Moul,serif;font-size:34px;line-height:1.4}
.sub{font-size:22px;opacity:.85;font-weight:500}.dom{font-weight:700;opacity:1;letter-spacing:.3px}
.mid{flex:1;display:flex;align-items:center}
h1{font-weight:700;font-size:FSpx;line-height:1.55;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;
 text-shadow:0 2px 12px rgba(0,0,0,.18)}
.bot{display:flex;align-items:center;gap:16px;font-size:24px;font-weight:500}
.pill{background:rgba(255,255,255,.95);color:PC;padding:6px 22px;border-radius:999px;font-weight:700}
.bar{margin-left:auto;opacity:.9}
</style></head><body>
<div class="top">LOGO<div><div class="brand">ខ្មែរ-អាស៊ី</div><div class="sub">Khmer-Asian News · <b class="dom">taprom.com</b></div></div></div>
<div class="mid"><h1>TITLE</h1></div>
<div class="bot">PILL<span class="bar">ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ</span></div>
</body></html>"""


def page(title: str, topic: str | None, lang: str = "km", src: str = "") -> str:
    name, colour, en = TOP.get(topic or "", ("", "#0a2f9e", ""))
    name = en if lang == "en" else name
    bg = ("linear-gradient(135deg,#7c2d12,#c2410c 55%,#ea580c)" if topic == "sport"
          else "linear-gradient(135deg,#0a2f9e,#1d3fb8 45%,#d81e3c)")
    n = len(title)
    fs, lines = (64, 3) if n <= 70 else (54, 4) if n <= 120 else (46, 5)
    pill = f'<span class="pill">{html.escape(name)}</span>' if name else ""
    return (PAGE.replace("BG", bg).replace("PC", colour).replace("FS", str(fs)).replace("LINES", str(lines))
            .replace("LOGO", LOGO).replace("PILL", pill).replace("TITLE", html.escape(title))
            .replace("ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ", html.escape(src or WORDS[lang]["tag"])))


PLAT = {"facebook": "Facebook", "tiktok": "TikTok", "instagram": "Instagram", "telegram": "Telegram", "bluesky": "Bluesky"}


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
        pg = _get(link)
        return _og(pg, "og:description") or _og(pg, "description"), clean_who(_og(pg, "og:title"))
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
.top{position:absolute;left:40px;top:34px;display:flex;align-items:center;gap:12px;background:rgba(10,47,158,.92);padding:8px 20px 8px 8px;border-radius:999px}
.top svg{width:48px;height:48px}.brand{font-family:Moul,serif;font-size:24px;line-height:1.3}.dom{font-size:21px;font-weight:700;padding-left:14px;margin-left:2px;border-left:2px solid rgba(255,255,255,.55);letter-spacing:.3px}
.bot{position:absolute;left:56px;right:56px;bottom:34px}
.pill{display:inline-block;background:PC;color:#fff;padding:4px 18px;border-radius:999px;font-weight:700;font-size:22px;margin-bottom:12px}
h1{font-weight:700;font-size:FSpx;line-height:1.5;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;
 text-shadow:0 2px 10px rgba(0,0,0,.5)}
.cr{margin-top:10px;font-size:17px;opacity:.85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.line{position:absolute;left:0;right:0;bottom:0;height:8px;background:#d81e3c}
</style></head><body>
<img class="ph" src="SRC"><div class="shade"></div>
<div class="top">LOGO<span class="brand">ខ្មែរ-អាស៊ី</span><span class="dom">taprom.com</span></div>
<div class="bot">PILL<h1>TITLE</h1><div class="cr">CREDIT</div></div><div class="line"></div>
</body></html>"""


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
            .replace("LOGO", LOGO).replace("PILL", pill).replace("TITLE", html.escape(title))
            .replace("CREDIT", html.escape(f"{kind} · {who}" if who else kind)))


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
.top{position:absolute;left:40px;top:34px;display:flex;align-items:center;gap:12px;background:rgba(10,47,158,.92);padding:8px 20px 8px 8px;border-radius:999px;color:#fff;font-family:'Kantumruy Pro',sans-serif}
.top svg{width:48px;height:48px}.brand{font-family:Moul,serif;font-size:24px;line-height:1.3}.dom{font-size:21px;font-weight:700;padding-left:14px;border-left:2px solid rgba(255,255,255,.55)}
.line{position:absolute;left:0;right:0;bottom:0;height:8px;background:#d81e3c}
</style></head><body><video id="bg" muted playsinline preload="auto" src="SRC#t=1"></video><video id="fg" muted playsinline preload="auto" src="SRC#t=1"></video><div class="play"></div>
<div class="top">LOGO<span class="brand">ខ្មែរ-អាស៊ី</span><span class="dom">taprom.com</span></div><div class="line"></div></body></html>"""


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


def reader_posts() -> list[dict]:
    """Readers' public posts (from the post server)."""
    posts, before = [], ""
    for _ in range(10):
        try:
            req = urllib.request.Request(API + "/api/feed" + (f"?before={before}" if before else ""), headers={"User-Agent": "khmerasian-cards"})
            page = json.loads(urllib.request.urlopen(req, timeout=25).read()).get("posts") or []
        except Exception as e:  # noqa: BLE001
            print("feed not read:", e)
            break
        posts += page
        if len(page) < 50:
            break
        before = page[-1]["created"]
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
            words = re.sub(r"https?://\S+", "", words).strip()
            title = mine or words or (p.get("user") or {}).get("name", "")
            src = {"km": f"ចែករំលែកពី {PLAT[plat]}", "en": f"Shared from {PLAT[plat]}"}
            if who:
                src = {k: f"{v} · {who[:40]}" for k, v in src.items()}
            for lang, cid in (("km", f"u{p['id']}"), ("en", f"u{p['id']}.en")):
                out[cid] = (title, p.get("topic"), {"from": src[lang]}, lang)
            posts_meta[f"u{p['id']}"] = {"t": title[:300], "d": (words if mine else "")[:300], "km": src["km"], "en": src["en"]}
            continue
        m, social = p.get("media"), p.get("link") and (p.get("platform") in ("facebook", "tiktok", "instagram", "telegram", "youtube") or "bsky.app/profile/" in (p.get("link") or ""))
        cid = f"u{p['id']}"
        if m and m.get("type") == "video":
            url = m["url"] if m["url"].startswith("http") else API + m["url"]
            out[cid] = ("", p.get("topic"), {"src": url, "video": True}, "km")
        elif not m and not social:
            words = re.sub(r"(^|\s)#[^\s#]+", " ", p.get("text") or "").strip() or (p.get("user") or {}).get("name", "")
            out[cid] = (words, p.get("topic"), None, "km")
    (OUT / "posts.json").write_text(json.dumps(posts_meta, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=0), encoding="utf-8")
    out["site"] = (WORDS["km"]["site"], None, None, "km")
    out["site.en"] = (WORDS["en"]["site"], None, None, "en")
    return out


def main() -> int:
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    want = wanted()
    for f in OUT.glob("*.jpg"):                       # stories that left the site
        if f.stem not in want:
            f.unlink()
    idx_file = OUT / "index.json"                      # what each card shows; a changed headline/photo = new card
    try:
        idx = json.loads(idx_file.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        idx = {}
    sig = {k: f"{DESIGN}|{t}|{(ph or {}).get('src', '')}{(ph or {}).get('from', '')}" for k, (t, _, ph, _l) in want.items()}
    todo = {k: v for k, v in want.items() if not (OUT / f"{k}.jpg").exists() or idx.get(k) != sig[k]}
    print(f"cards: {len(want)} wanted, {len(todo)} to make")
    if not todo:
        return 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for k, (title, topic, ph, lang) in todo.items():
            if ph and ph.get("video"):                   # a reader's video: its own frame, no words (Mak, 7 Dec)
                try:
                    pg.set_content(VIDEO.replace("SRC", html.escape(ph["src"])).replace("LOGO", LOGO), wait_until="load", timeout=60000)
                    pg.wait_for_function("[...document.querySelectorAll('video')].every(v=>v.readyState>=2)", timeout=60000)
                    pg.wait_for_timeout(500)
                    pg.screenshot(path=str(OUT / f"{k}.jpg"), type="jpeg", quality=84)
                except Exception as e:  # noqa: BLE001
                    print("video card", k, e)
                    sig.pop(k, None)                       # try again next run
                continue
            try:
                if ph and ph.get("from"):                   # shared social post: words card with "from <platform>"
                    pg.set_content(page(title, topic, lang, ph["from"]), wait_until="networkidle", timeout=30000)
                    ph = None
                else:
                    pg.set_content(photo_page(title, topic, ph, lang) if ph else page(title, topic, lang), wait_until="networkidle", timeout=30000)
                if ph and not pg.evaluate("(()=>{const i=document.querySelector('img.ph');return i.complete&&i.naturalWidth>0})()"):
                    pg.set_content(page(title, topic, lang), wait_until="networkidle")      # photo would not load: text card
            except Exception as e:  # noqa: BLE001
                print("card", k, e)
                pg.set_content(page(title, topic, lang), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(OUT / f"{k}.jpg"), type="jpeg", quality=82)
        b.close()
    idx_file.write_text(json.dumps({k: sig[k] for k in want if k in sig}, ensure_ascii=False, indent=0), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
