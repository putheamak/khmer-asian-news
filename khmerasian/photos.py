"""One photo per talking point (Mak's rule, 3-4 Dec 2026), within MEDIA_POLICY.md:

1. an original post we may embed: a Telegram PHOTO post first (Telegram cannot play big videos inside other sites),
   then a TV channel's YouTube video, then a Telegram video post;
2. when there is none (stories reported only by websites, often foreign news): a free-licence photo of the place
   from Wikimedia Commons ("Quality images" only), shown with author and licence and labelled as a photo of the
   place, not of the event. We link to Commons' own copy (never re-hosted) and never use AI images.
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
PHOTO_V = 2          # bump when the filters change: earlier picks are made again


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


def add_photos(stories: list[dict], cfg: dict) -> int:
    """Give each story without an embeddable post one free-licence photo of its place. Returns how many were added."""
    pc = cfg.get("photos") or {}
    if pc.get("enabled", True) is False:
        return 0
    cache = read_json(CACHE, {})
    fresh = (datetime.now(timezone.utc) - timedelta(days=pc.get("cache_days", 7))).isoformat()
    added = 0
    for s in stories:
        if s.get("media") or (s.get("photo") and s["photo"].get("v") == PHOTO_V):
            continue
        s.pop("photo", None)
        text = " ".join([s.get("title_en") or "", s.get("title") or ""] + [r.get("title", "") for r in s.get("refs") or []])
        if SAD.search(text):
            continue
        place = place_for(s, cfg)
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
        s["photo"] = {**photos[n], "place": label, "illus": True, "v": PHOTO_V}
        added += 1
    write_json(CACHE, cache)
    log.info("Place photos added: %d", added)
    return added
