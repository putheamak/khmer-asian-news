"""One photo per talking point (Mak's rule, 3-4 Dec 2026), within MEDIA_POLICY.md:

1. an original post we may embed: a Telegram PHOTO post first (Telegram cannot play big videos inside other sites),
   then a TV channel's YouTube video, then a Telegram video post;
2. when there is none: a photo matching the TOPIC (Mak, 4 Dec 2026). Gemini picks 2-3 plain English search words
   from the headlines ("data breach laptop"); we search Unsplash (then Pexels), free licences that allow this use,
   and show the photographer's credit with a link, labelled "Illustration" (it shows the topic, not the event).
   Unsplash's rules: hotlink their image, credit "Photo by X on Unsplash", and tell them when a photo is used.
3. else a free-licence photo of the place from Wikimedia Commons ("Quality images" only), credited and labelled
   as a photo of the place, not of the event. Everything is linked, never re-hosted, and never AI-made.
A story with no place we can name (e.g. a person's death abroad) gets no photo rather than a misleading one.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .common import DATA, log, read_json, write_json

CACHE = DATA / "photos_cache.json"
UA = "KhmerAsianNews/1.0 (https://putheamak.github.io/khmer-asian-news/; free news site)"
FREE = ("cc by", "cc-by", "cc0", "public domain", "pd")
NOT_PLACE = re.compile(r"\b(flag|map|logo|coat of arms|seal|emblem|insect|spider|beetle|moth|butterfly|snake|nude|naked|"
                       r"portrait|diagram|chart|document|stamp|coin|banknote|grave|tomb|cemetery|funeral|weapon|gun|tank|"
                       r"military|army|soldier|protest|police|accident|fire|flood|dead|skull|"
                       r"sadhu|sadu|monk|man|woman|men|women|girl|boy|child|children|people|vendor|worship|ritual|"
                       r"wedding|bride|ship|boat|train|bus|aircraft|airplane|car)\b", re.I)
# a pretty place photo next to news of deaths or disasters would be wrong: those stories get no place photo
SAD = re.compile(r"\b(dead|death|deaths|dies|died|killed|kill|missing|flood|floods|earthquake|landslide|crash|fire|"
                 r"disaster|victims?|funeral|storm|typhoon|drown\w*|ស្លាប់|គ្រោះថ្នាក់|ទឹកជំនន់|បាត់ខ្លួន)\b", re.I)
PHOTO_V = 5
BAD_WORDS = re.compile(r"\b(weapon|gun|blood|dead|death|corpse|nude|naked|flag|war|bomb|soldier|police|prison|drug)\b")          # bump when the filters change: earlier picks are made again


def pick_embed(media: list[dict]) -> list[dict]:
    """The one original post to embed: Telegram photo > YouTube video > Telegram video."""
    tg_photo = [m for m in media if "t.me/" in m["link"] and m.get("type") != "video"]
    yt = [m for m in media if "youtube.com/" in m["link"] or "youtu.be/" in m["link"]]
    tg_video = [m for m in media if "t.me/" in m["link"] and m.get("type") == "video"]
    return (tg_photo + yt + tg_video)[:1]


def _strip(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons_search(query: str, limit: int = 30) -> list[dict]:
    """Free-licence 'Quality images' of a place on Wikimedia Commons (landscape, no flags/maps/people)."""
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6", "gsrlimit": str(limit),
         "gsrsearch": f'{query} incategory:"Quality_images" filetype:bitmap', "prop": "imageinfo",
         "iiprop": "url|extmetadata|size", "iiurlwidth": "960", "origin": "*"}
    req = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        pages = (json.loads(r.read()).get("query") or {}).get("pages") or {}
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = _strip((meta.get("LicenseShortName") or {}).get("value", ""))
        title = p.get("title", "")
        desc = _strip((meta.get("ImageDescription") or {}).get("value", ""))[:300]
        if not lic or not lic.lower().startswith(FREE) or NOT_PLACE.search(title + " " + desc):
            continue
        if not ii.get("thumburl") or ii.get("width", 0) < ii.get("height", 1) * 1.2:      # landscape only
            continue
        author = _strip((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons"
        out.append({"src": ii["thumburl"], "page": ii.get("descriptionurl") or "", "author": author[:80],
                    "licence": lic, "title": title.removeprefix("File:").rsplit(".", 1)[0][:90]})
    return out


WORDS_PROMPT = """Give 2 or 3 plain English words to search a free stock-photo library for ONE neutral photo that
illustrates the topic of this news story (not the event itself). No names of people, companies or brands, no
violence, no flags. Examples: "data breach laptop", "rice field harvest", "airport plane", "bank building",
"electricity power lines", "factory workers".
If the story is about a specific culture, tradition, ceremony, religion or people (for example a Khmer wedding, a
Cambodian festival, a royal event), answer "none": a stock photo from another country would misrepresent it.
Return JSON: {{"words": "..."}}

Headlines:
{items}
"""


def photo_words(story: dict, cfg: dict) -> str | None:
    """Search words for a topic photo: from the summary writer if it gave some, else one small Gemini call."""
    import os
    if story.get("photo_words"):
        return None if story["photo_words"] == "none" else story["photo_words"]
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    from .brief import _post
    bc = cfg.get("brief") or {}
    items = "\n".join(f"- {r.get('title', '')}" for r in (story.get("refs") or [])[:6])
    if story.get("title_en"):
        items = f"- {story['title_en']}\n" + items
    for model in [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-2.5-flash"])):
        try:
            w = str(_post(model, key, WORDS_PROMPT.format(items=items), task="photo", light=True).get("words") or "").strip().lower()
        except Exception as e:  # noqa: BLE001
            log.warning("Photo words failed (%s): %s", model, e)
            continue
        w = re.sub(r"[^a-z ]", "", w)[:40].strip()
        if w == "none":
            story["photo_words"] = "none"
            return None
        if w and not BAD_WORDS.search(w):
            story["photo_words"] = w
            return w
    return None


def _get(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **headers})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def unsplash_search(words: str, key: str) -> list[dict]:
    q = urllib.parse.urlencode({"query": words, "orientation": "landscape", "per_page": "12", "content_filter": "high"})
    d = _get("https://api.unsplash.com/search/photos?" + q, {"Authorization": f"Client-ID {key}", "Accept-Version": "v1"})
    out = []
    utm = "utm_source=khmer_asian_news&utm_medium=referral"
    for p in d.get("results") or []:
        u = p.get("user") or {}
        out.append({"src": (p.get("urls") or {}).get("regular", ""), "page": f"{(p.get('links') or {}).get('html', '')}?{utm}",
                    "author": (u.get("name") or "")[:80], "author_page": f"{(u.get('links') or {}).get('html', '')}?{utm}",
                    "licence": "Unsplash License", "site": "Unsplash", "site_page": f"https://unsplash.com/?{utm}",
                    "ping": (p.get("links") or {}).get("download_location", ""), "title": (p.get("alt_description") or words)[:90]})
    return [x for x in out if x["src"] and x["author"]]


def pexels_search(words: str, key: str) -> list[dict]:
    q = urllib.parse.urlencode({"query": words, "orientation": "landscape", "per_page": "12"})
    d = _get("https://api.pexels.com/v1/search?" + q, {"Authorization": key})
    return [{"src": (p.get("src") or {}).get("large", ""), "page": p.get("url", ""), "author": (p.get("photographer") or "")[:80],
             "author_page": p.get("photographer_url", ""), "licence": "Pexels License", "site": "Pexels",
             "site_page": "https://www.pexels.com", "title": (p.get("alt") or words)[:90]}
            for p in d.get("photos") or [] if (p.get("src") or {}).get("large")]


FIT_PROMPT = """A news story and descriptions of {n} stock photos. Which ONE photo fits the story's topic well
enough that a reader would not be misled or confused? It must match the subject (not just one word). It must not
show a different country's culture, a person who could be mistaken for someone in the story, or anything unrelated.
If none fits well, answer null. Return JSON: {{"photo": number or null}}

Story: {story}

Photos:
{photos}
"""


def fits(story: dict, photos: list[dict], cfg: dict) -> int | None:
    """Gemini checks the photo descriptions against the story; index of the best photo, or None."""
    import os
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    from .brief import _post
    bc = cfg.get("brief") or {}
    st = (story.get("title_en") or story.get("title") or "") + ". " + (story.get("brief_en") or "")[:400]
    lst = "\n".join(f"{i + 1}. {p.get('title') or '(no description)'}" for i, p in enumerate(photos))
    for model in [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-2.5-flash"])):
        try:
            v = _post(model, key, FIT_PROMPT.format(n=len(photos), story=st, photos=lst), task="photo", light=True).get("photo")
            return int(v) - 1 if isinstance(v, (int, float)) and 0 < int(v) <= len(photos) else None
        except Exception as e:  # noqa: BLE001
            log.warning("Photo check failed (%s): %s", model, e)
    return None


def topic_photo(story: dict, cfg: dict, cache: dict, used: set | None = None) -> dict | None:
    """One topic photo for a story (Unsplash first, then Pexels), the same photo every time for the same story."""
    import os
    keys = {"unsplash": os.environ.get("UNSPLASH_ACCESS_KEY"), "pexels": os.environ.get("PEXELS_API_KEY")}
    if not any(keys.values()) or (cfg.get("photos") or {}).get("topic_photos", True) is False:
        return None
    words = photo_words(story, cfg)
    if not words:
        return None
    fresh = (datetime.now(timezone.utc) - timedelta(days=(cfg.get("photos") or {}).get("cache_days", 7))).isoformat()
    for site, fn in (("unsplash", unsplash_search), ("pexels", pexels_search)):
        if not keys[site]:
            continue
        ck = f"{site}:{words}"
        c = cache.get(ck)
        if not c or c.get("at", "") < fresh:
            try:
                c = cache[ck] = {"at": datetime.now(timezone.utc).isoformat(), "photos": fn(words, keys[site])}
            except Exception as e:  # noqa: BLE001
                log.warning("%s search failed for %r: %s", site, words, e)
                continue
        photos = [p for p in c.get("photos") or [] if photo_id(p) not in (used or set())]   # never a photo already on the site
        if photos:
            n = fits(story, photos[:8], cfg)
            if n is None:                            # none of them fits the story: no photo is better
                story["photo_words"] = "none"
                return None
            ph = dict(photos[n])
            if ph.pop("ping", "") and site == "unsplash":      # Unsplash asks to be told when a photo is used
                try:
                    _get(photos[n]["ping"], {"Authorization": f"Client-ID {keys['unsplash']}"})
                except Exception:  # noqa: BLE001
                    pass
            return {**ph, "kind": "topic", "words": words, "v": PHOTO_V}
    return None


def place_for(story: dict, cfg: dict) -> tuple[str, str] | None:
    """(label, search words) of the place a story is about, or None."""
    pc = cfg.get("photos") or {}
    places = pc.get("places") or {}
    for c in story.get("countries") or []:                   # Southeast Asian countries found by the radar
        if c in places:
            return places[c]["label"], places[c]["query"]
    text = " ".join([story.get("title_en") or "", story.get("title") or ""] + [r.get("title", "") for r in story.get("refs") or []]).lower()
    for key, p in places.items():                           # other places named in the headlines (Nepal, Japan…)
        if any(re.search(rf"\b{re.escape(w.lower())}\b", text) for w in p.get("words") or []):
            return p["label"], p["query"]
    return None


def photo_id(ph: dict | None) -> str:
    """The same photo, however the address is written: Unsplash adds different "?ixid=…" parts to each search result,
    so compare the address WITHOUT its query (bug found by Mak on 5 Dec: one handshake photo on two stories)."""
    src = (ph or {}).get("src") or ""
    return src.split("?", 1)[0]


def add_photos(stories: list[dict], cfg: dict) -> int:
    """Give each story without an embeddable post one free-licence photo of its place. Returns how many were added."""
    pc = cfg.get("photos") or {}
    if pc.get("enabled", True) is False:
        return 0
    cache = read_json(CACHE, {})
    fresh = (datetime.now(timezone.utc) - timedelta(days=pc.get("cache_days", 7))).isoformat()
    added = 0
    # Mak, 5 Dec: a photo is never used for two stories, and a story keeps its photo once it has one.
    # Earliest story first, so it keeps its photo; a later story with the same photo gets another one.
    used: set[str] = set()
    for s in sorted(stories, key=lambda x: x.get("published") or x.get("first") or ""):
        ph = s.get("photo")
        if s.get("media") or not ph:
            continue
        if photo_id(ph) in used:
            s.pop("photo")
            s.pop("photo_tried", None)               # a duplicate: choose again below
            s["photo_words"] = s.get("photo_words") if s.get("photo_words") != "none" else None
        else:
            used.add(photo_id(ph))
    for s in sorted(stories, key=lambda x: x.get("published") or x.get("first") or ""):
        if s.get("media") or s.get("photo") or s.get("photo_tried") == PHOTO_V:
            continue                                 # has a post/photo, or was already tried: no new attempt
        s["photo_tried"] = PHOTO_V
        text = " ".join([s.get("title_en") or "", s.get("title") or ""] + [r.get("title", "") for r in s.get("refs") or []])
        if SAD.search(text):
            continue
        tp = topic_photo(s, cfg, cache, used)
        if tp:
            s["photo"] = tp
            used.add(photo_id(tp))
            added += 1
            continue
        place = place_for(s, cfg) if pc.get("place_photos", True) else None
        if not place:
            continue
        label, query = place
        c = cache.get(query)
        if not c or c.get("at", "") < fresh or c.get("v") != PHOTO_V:
            try:
                c = {"at": datetime.now(timezone.utc).isoformat(), "v": PHOTO_V, "photos": commons_search(query)}
                cache[query] = c
            except Exception as e:  # noqa: BLE001
                log.warning("Commons search failed for %s: %s", query, e)
                continue
        photos = c.get("photos") or []
        if not photos:
            continue
        n = int(hashlib.sha1(s["key"].encode()).hexdigest(), 16) % len(photos)   # same story, same photo
        s["photo"] = {**photos[n], "place": label, "illus": True, "kind": "place", "site": "Wikimedia Commons", "v": PHOTO_V}
        added += 1
    write_json(CACHE, cache)
    log.info("Place photos added: %d", added)
    return added
