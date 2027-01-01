"""Bayon «បាយ័ន» — the video library of knowledge (Mak, 12 Dec 2026).

Knowledge videos (science, earth & space, history, economy, technology & AI, discoveries, sport knowledge) in Khmer
and English, from a list of YouTube channels the editor chose (config.yaml `bayon:`). Rules (RULES.md "Bayon"):
  * YouTube's own player only: never downloaded or re-hosted; credit + link to the channel; skipped if the owner
    blocked embedding, if it is age-restricted, or removed.
  * Tier A channels (broadcasters, science bodies) go live; tier B (creators) wait for the editor's tap.
  * Left out: conspiracy/pseudoscience, other people's AI-made videos, sport news (sport KNOWLEDGE only), kids' videos.
  * No Gemini: the creators' own titles and descriptions.
Writes docs/bayon.json (what the site shows) and keeps the library in data/bayon.json (knowledge does not expire).
"""
from __future__ import annotations

import html
import json
import logging
import math
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

import feedparser

from .collect import youtube_channel_id, UA
from .common import ROOT
from .text import is_khmer

log = logging.getLogger("khmerasian.bayon")
OUT = ROOT / "docs" / "bayon.json"
COURSES_OUT = ROOT / "docs" / "bayon-courses.json"   # 22 Dec 20:25: courses are PUBLIC (Mak)   # 22 Dec (Mak): Skills, courses, suggestions — PRIVATE (editor) first
STATE = ROOT / "data" / "bayon.json"
LIFE_OUT = ROOT / "docs" / "bayon-life.json"         # 27 Dec 14:50 (Mak): «បំណិនជីវិត / Life skills» public; what waits for him carries r = 1
PUBLIC_LIST = ROOT / "public_service.yaml"            # 27 Dec (Mak): «សេវាសាធារណៈ / Public service», chosen by hand
PUBLIC_OUT = ROOT / "docs" / "bayon-public.json"
TOPICS = ("science", "space", "history", "economy", "tech", "discovery", "health", "sport")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def has_word(text: str, w: str) -> bool:
    """English words match whole words only ('ai' is not in 'said'); Khmer has no spaces, so it matches inside text."""
    w = str(w).lower()
    if w.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", text) is not None
    return w in text


def topic_of(text: str, keywords: dict, default: str | None) -> str | None:
    """The topic with the most keywords in the title/description (Khmer or English); else the channel's topic."""
    t = text.lower()
    best, hits = None, 0
    for topic, words in keywords.items():
        n = sum(1 for w in words if has_word(t, w))
        if n > hits:
            best, hits = topic, n
    return best or default


def words_for(ch: dict, cfg: dict) -> dict:
    """The topic words a channel may match: all of them, or only its `topics:` (RFI Khmer: space and science).
    The `skills_words` count only for channels whose `topics:` include skills (22 Dec), so the public library never moves."""
    w = dict(cfg.get("topic_words", {}))
    if "skills" in (ch.get("topics") or []):
        w["skills"] = cfg.get("skills_words", [])
    return {k: v for k, v in w.items() if k in ch["topics"]} if ch.get("topics") else w


def skip_reason(title: str, desc: str, cfg: dict, topic: str | None) -> str | None:
    """Why a video stays out of Bayon (None = it may go in)."""
    t = f"{title}\n{desc}".lower()
    for w in cfg.get("skip_words", []):
        if has_word(t, w):
            return f"skip word '{w}'"
    for w in cfg.get("ai_made_words", []):
        if has_word(t, w):
            return f"AI-made '{w}'"
    if topic == "sport":
        for w in cfg.get("sport_news_words", []):
            if has_word(title.lower(), w):
                return f"sport news '{w}'"
    return None


def parse_channel(ch: dict, raw: bytes | str, cfg: dict) -> list[dict]:
    """One channel's public feed → Bayon videos (newest 15 that YouTube's feed gives)."""
    p = feedparser.parse(raw)
    out = []
    for e in p.entries:
        vid = e.get("yt_videoid") or (re.search(r"v=([\w-]{11})", e.get("link", "")) or [None, None])[1]
        if not vid:
            continue
        title = (e.get("title") or "").strip()
        desc = re.sub(r"\s+", " ", e.get("summary") or e.get("media_description") or "").strip()
        try:
            pub = datetime.fromisoformat(e.get("published", "").replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            pub = _now()
        try:
            views = int((e.get("media_statistics") or {}).get("views") or 0)
        except (TypeError, ValueError):
            views = 0
        # only_topic_words: a news channel (RFI Khmer) gives only videos whose own words match a knowledge topic
        topic = topic_of(f"{title} {desc[:300]}", words_for(ch, cfg), None if ch.get("only_topic_words") else ch.get("topic"))
        if ch.get("only_topic_words") and any(has_word(title.lower(), w) for w in cfg.get("news_words", [])):
            continue
        why = skip_reason(title, desc, cfg, topic)
        if why:
            log.info("Bayon skip %s (%s): %s", vid, why, title[:60])
            continue
        if not topic:
            continue
        lang = "km" if is_khmer(title) else ch.get("lang", "en")
        out.append({"id": vid, "title": title[:200], "desc": desc[:220], "channel": ch["name"], "handle": ch.get("handle", ""),
                    "tier": ch.get("tier", "B"), "lang": lang, "topic": topic, "published": pub.isoformat(timespec="seconds"),
                    "views": views, **({"priv": True} if ch.get("private") else {})})
    return out


def is_short(vid: str) -> bool | None:
    """YouTube answers /shorts/<id> only for Shorts (other videos are redirected to /watch). None = could not tell."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):  # noqa: D401
            return None
    try:
        op = urllib.request.build_opener(NoRedirect)
        r = op.open(urllib.request.Request(f"https://www.youtube.com/shorts/{vid}", method="HEAD", headers={"User-Agent": UA}), timeout=15)
        return r.status == 200
    except urllib.error.HTTPError as e:
        return False if e.code in (301, 302, 303, 307, 308) else None
    except Exception:  # noqa: BLE001
        return None


def api_details(ids: list[str]) -> dict:
    """Length, kids' flag and embeddable from the YouTube Data API — only if the YOUTUBE_API_KEY secret is set."""
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key or not ids:
        return {}
    out = {}
    for i in range(0, len(ids), 50):
        url = ("https://www.googleapis.com/youtube/v3/videos?part=contentDetails,status,statistics&id="
               + ",".join(ids[i:i + 50]) + "&key=" + key)
        try:
            d = json.loads(urllib.request.urlopen(url, timeout=25).read())
        except Exception as e:  # noqa: BLE001
            log.warning("YouTube API failed: %s", e)
            return out
        for it in d.get("items", []):
            dur = it.get("contentDetails", {}).get("duration", "")
            m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur)
            secs = sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0
            st = it.get("status", {})
            sta = it.get("statistics", {})
            out[it["id"]] = {"secs": secs, "kids": bool(st.get("madeForKids")), "embed": st.get("embeddable", True),
                             "views": int(sta.get("viewCount") or 0), "likes": int(sta.get("likeCount") or 0)}
    return out


def fetch_feed(cid: str, tries: int = 4, pages: int = 1) -> bytes:
    """The channel's video list. With the YOUTUBE_API_KEY secret: YouTube's API (reliable, 50 newest). Without it:
    the free feed, tried again a few times — YouTube often answers cloud servers with '503' (12 Dec)."""
    if os.environ.get("YOUTUBE_API_KEY"):
        try:
            return api_feed(cid, pages)
        except Exception as e:  # noqa: BLE001
            log.warning("Bayon API list failed for %s: %s — trying the free feed", cid, e)
    import time
    last = None
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}",
                                                                 headers={"User-Agent": UA}), timeout=25).read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep((3, 8, 20, 30)[min(i, 3)])
    raise last


def api_feed(cid: str, pages: int = 1, playlist: str | None = None) -> bytes:
    """The newest uploads (50 per page) — or a playlist's videos — through the YouTube Data API, written as a feed
    so one reader handles both."""
    import urllib.parse
    from xml.sax.saxutils import escape
    items, token = [], ""
    for _ in range(max(1, pages)):
        q = {"part": "snippet", "maxResults": 50, "playlistId": playlist or "UU" + cid[2:], "key": os.environ["YOUTUBE_API_KEY"]}
        if token:
            q["pageToken"] = token
        d = json.loads(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/playlistItems?" + urllib.parse.urlencode(q), timeout=25).read())
        items += d.get("items") or []
        token = d.get("nextPageToken")
        if not token:
            break
    entries = []
    for it in items:
        sn = it.get("snippet") or {}
        vid = (sn.get("resourceId") or {}).get("videoId")
        if not vid or sn.get("title") in ("Private video", "Deleted video"):
            continue
        entries.append(f'<entry><yt:videoId>{vid}</yt:videoId><title>{escape(sn.get("title", ""))}</title>'
                       f'<link rel="alternate" href="https://www.youtube.com/watch?v={vid}"/><published>{sn.get("publishedAt", "")}</published>'
                       f'<media:group><media:description>{escape(sn.get("description", "")[:600])}</media:description></media:group></entry>')
    return ('<?xml version="1.0" encoding="UTF-8"?><feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
            'xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">' + "".join(entries) + "</feed>").encode()


def score(v: dict, now: datetime) -> float:
    """Ranking: trusted channels first, then how much people watch it per day, then how new it is."""
    try:
        age_days = max(1.0, (now - datetime.fromisoformat(v["published"])).total_seconds() / 86400)
    except Exception:  # noqa: BLE001
        age_days = 30.0
    per_day = (v.get("views") or 0) / age_days
    # 22 Dec (Mak: "useful, not only popular"): viewers who press 👍 — up to +1 at 4 likes per 100 views
    useful = min(1.0, (v["likes"] / v["views"]) / 0.04) if v.get("likes") and v.get("views") else 0.0
    # knowledge does not go stale (12 Dec): age costs at most 1 point; Khmer first on a Khmer-first site
    return round((2.0 if v.get("tier") == "A" else 0.0) + (1.0 if v.get("lang") == "km" else 0.0)
                 + math.log10(1 + per_day) - min(age_days, 730) / 730 + useful, 3)


def yt_api(path: str, **q) -> dict:
    """One call to the YouTube Data API (key from the YOUTUBE_API_KEY secret)."""
    import urllib.parse
    q["key"] = os.environ["YOUTUBE_API_KEY"]
    return json.loads(urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode(q), timeout=25).read())


def find_courses(ch: dict, cid: str, cfg: dict, api=None) -> list[dict]:
    """22 Dec (Mak): a teacher's playlists that look like COURSES (lessons in order): the playlist ids the editor listed
    (`course_playlists`), plus — with `courses: auto` — the channel's playlists whose title has a course word
    (មេរៀន, ថ្នាក់ទី, lesson, course…) and at least 3 videos. 1 API unit per 50 playlists."""
    api = api or yt_api
    out = [{"id": p if isinstance(p, str) else p["id"], "title": None if isinstance(p, str) else p.get("title")} for p in ch.get("course_playlists", [])]
    if ch.get("courses") == "auto":
        words = [w.lower() for w in cfg.get("course_words", [])]
        token = ""
        for _ in range(4):
            d = api("playlists", part="snippet,contentDetails", channelId=cid, maxResults=50, **({"pageToken": token} if token else {}))
            for it in d.get("items") or []:
                t = (it.get("snippet") or {}).get("title", "")
                n = int((it.get("contentDetails") or {}).get("itemCount") or 0)
                if n >= 3 and any(has_word(t.lower(), w) for w in words) and not any(has_word(t.lower(), w) for w in cfg.get("news_words", [])):
                    out.append({"id": it["id"], "title": t, "count": n})
            token = d.get("nextPageToken")
            if not token:
                break
    seen, uniq = set(), []
    for c in out:
        if c["id"] not in seen:
            seen.add(c["id"])
            uniq.append(c)
    return uniq[: int(ch.get("courses_max", 20))]


def search_skills(cfg: dict, api=None) -> list[dict]:
    """22 Dec (Mak): a few YouTube searches a day for skill topics (100 API units each, so few) → suggestions that
    wait for the editor. Only embeddable, safe-search videos of 4–60 minutes."""
    api = api or yt_api
    out = []
    qs, n = cfg.get("skills_search", []), int(cfg.get("skills_search_max", 4))
    if len(qs) > n:                                           # 27 Dec: the searches take turns, so every day brings other subjects
        at = _now().toordinal() * n % len(qs)
        qs = (qs + qs)[at:at + n]
    for q in qs:
        q = q if isinstance(q, dict) else {"q": q}
        try:
            d = api("search", part="snippet", q=q["q"], type="video", maxResults=25, regionCode="KH", safeSearch="strict",
                    videoEmbeddable="true", videoDuration="medium", relevanceLanguage=q.get("lang", "km"))
        except Exception as e:  # noqa: BLE001
            log.warning("Bayon skill search failed %s: %s", q["q"], e)
            continue
        for it in d.get("items") or []:
            sn, vid = it.get("snippet") or {}, (it.get("id") or {}).get("videoId")
            if vid:
                out.append({"id": vid, "title": html.unescape(sn.get("title", ""))[:200], "desc": html.unescape(sn.get("description", ""))[:220],
                            "channel": html.unescape(sn.get("channelTitle", "")), "handle": "", "cid": sn.get("channelId"),
                            "published": sn.get("publishedAt", ""), "q": q["q"], "g": q.get("g"), "topic": q.get("topic", "skills")})
    return out


POPULAR_DROP = {"10", "17", "20", "23", "24", "25"}   # music, sport, games, comedy, entertainment, news & politics (radar rules)


def popular_kh(cfg: dict, api=None) -> tuple[list[dict], list[dict]]:
    """22 Dec (Mak): YouTube's most-watched videos in Cambodia (1 API unit). Videos that fit Bayon's topics become
    suggestions for the editor; the rest is only a list of what people watch (never published as news). Music, sport,
    games, entertainment and news & politics are dropped."""
    api = api or yt_api
    d = api("videos", part="snippet,statistics,contentDetails,status", chart="mostPopular", regionCode="KH", maxResults=50)
    fit, watching = [], []
    words = dict(cfg.get("topic_words", {}), skills=cfg.get("skills_words", []))
    for it in d.get("items") or []:
        sn, st = it.get("snippet") or {}, it.get("statistics") or {}
        title, desc = sn.get("title", ""), sn.get("description", "")
        if sn.get("categoryId") in POPULAR_DROP or skip_reason(title, desc, cfg, None):
            continue
        if any(has_word(title.lower(), w) for w in cfg.get("news_words", []) + cfg.get("sport_news_words", [])):
            continue
        v = {"id": it["id"], "title": title[:200], "channel": sn.get("channelTitle", ""), "views": int(st.get("viewCount") or 0)}
        topic = topic_of(f"{title} {desc[:300]}", words, None)
        if topic and (it.get("status") or {}).get("embeddable", True) and not (it.get("status") or {}).get("madeForKids"):
            fit.append(dict(v, topic=topic, desc=desc[:220], handle="", published=sn.get("publishedAt", "")))
        else:
            watching.append(v)
    return fit, watching


FOREIGN = re.compile(r"[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\u0400-\u04ff\u1ea0-\u1ef9\u0600-\u06ff\u0900-\u0dff]")      # Thai, Japanese, Chinese, Korean, Cyrillic, Vietnamese, Arabic, Indian scripts


def song_ranks(charts: dict, now: datetime, days: int) -> list[str]:
    """27 Dec 15:54 (Mak: "most listened … by Cambodian only per the same period"): song ids, most listened first, from YouTube's Cambodia chart of each of
    the last `days` days (first place = most points). The view numbers on the cards are the whole world's and are never used for the order."""
    since, pts = (now - timedelta(days=days)).strftime("%Y-%m-%d"), {}
    for day, ids in sorted(charts.items(), reverse=True):
        if day > since:
            for i, vid in enumerate(ids):
                pts[vid] = pts.get(vid, 0) + max(1, 50 - i)
    return sorted(pts, key=lambda i: -pts[i])


def chart_now(state: dict, lib: dict, now: datetime, api=None) -> None:
    """1 Jan 2027 21:40 (Mak): the numbers on the song page are the places in the chart of TODAY, read again at every run (1 unit), not once a day."""
    try:
        items = (api or yt_api)("videos", part="snippet,statistics", chart="mostPopular", regionCode="KH", videoCategoryId="10", maxResults=50).get("items") or []
    except Exception as e:  # noqa: BLE001
        log.warning("Bayon song chart (again today) failed: %s", e)
        return
    if items:
        state.setdefault("song_chart", {})[now.strftime("%Y-%m-%d")] = [x["id"] for x in items]
        state["chart_at"] = now.isoformat(timespec="seconds")
        state["chart_names"] = {x["id"]: html.unescape((x.get("snippet") or {}).get("title", "")) for x in items}
        for x in items:
            if x["id"] in lib:
                lib[x["id"]]["views"] = max(lib[x["id"]].get("views", 0), int((x.get("statistics") or {}).get("viewCount") or 0))


def chart_name(title: str, cfg: dict) -> str:
    """A short title for the note on the song page; "" (only the number) when the title has a word that never goes on the site."""
    if skip_reason(title, "", cfg, None) or any(has_word(title.lower(), w) for w in cfg.get("chart_name_skip", [])):
        return ""
    t = re.split(r"\s*[|\[]", title)[0]
    m = re.match(r"(.*?cover song)\b", t, re.I)
    return (m.group(1) if m else t).strip(" .…-")[:70]


def trending(cfg: dict, api=None, chart: list | None = None, songs_only: bool = False) -> list[dict]:
    """27 Dec 14:50 (Mak): trending songs, Khmer and English (YouTube's music chart in Cambodia, 1 API unit) and new videos about Cambodia (travel, food, culture;
    100 units a search) for his review in «Skills». Never by itself on the site. Left out: remixes, AI songs, long mixes, border/politics/crime.
    1 Jan 2027 (Mak): covers and Khmer songs with a foreign melody are songs of the chart too (`song_allow`); songs_only = only the chart."""
    api, out = api or yt_api, []

    def add(sn, vid, topic, views=0):
        title, desc, ch = (html.unescape(sn.get(k, "")) for k in ("title", "description", "channelTitle"))
        low = f"{title}\n{ch}".lower()
        skip = [w for w in cfg.get("trend_skip", []) if topic != "songs" or w not in cfg.get("song_allow", [])]
        if any(has_word(low, w) for w in skip) or skip_reason(title, desc[:300], cfg, None) or any(has_word(low, w) for w in cfg.get("news_words", [])):
            return
        if FOREIGN.search(title) and not (topic == "songs" and is_khmer(title)) or (topic == "songs" and FOREIGN.search(f"{ch} {desc[:200]}") and not is_khmer(f"{title} {ch} {desc[:500]}")) \
                or (topic == "cambodia" and not any(has_word(low, w) for w in cfg.get("cambodia_words", ["cambodia", "កម្ពុជា"]))):
            return
        if any(o["id"] == vid for o in out) or topic != "songs" and sum(o["channel"] == ch for o in out) >= 2:      # at most 2 of one channel a day; songs: the chart as it is
            return
        out.append({"id": vid, "title": title[:200], "desc": desc[:220], "channel": ch, "handle": "", "cid": sn.get("channelId"), "published": sn.get("publishedAt", ""),
                    "topic": topic, "views": views, "found": "trend"})
    try:
        for it in api("videos", part="snippet,statistics,contentDetails", chart="mostPopular", regionCode="KH", videoCategoryId="10", maxResults=50).get("items") or []:
            if chart is not None:
                chart.append(it["id"])                       # the whole chart in its order, for song_ranks
            if not re.match(r"PT(\d+H|(1\d|[2-9]\d)M)", (it.get("contentDetails") or {}).get("duration", "")):       # 10 minutes and more = a mix, not a song
                add(it.get("snippet") or {}, it["id"], "songs", int((it.get("statistics") or {}).get("viewCount") or 0))
    except Exception as e:  # noqa: BLE001
        log.warning("Bayon song chart failed: %s", e)
    if songs_only:
        return out
    qs, n = cfg.get("cambodia_search", []), int(cfg.get("cambodia_search_max", 2))
    at = _now().toordinal() * n % max(1, len(qs))
    since = (_now() - timedelta(days=int(cfg.get("cambodia_days", 45)))).strftime("%Y-%m-%dT00:00:00Z")
    for q in (qs + qs)[at:at + min(n, len(qs))]:
        try:
            for it in api("search", part="snippet", q=q, type="video", order="viewCount", maxResults=25, regionCode="KH", safeSearch="strict", videoEmbeddable="true",
                          publishedAfter=since, videoCategoryId="19").get("items") or []:
                if (it.get("id") or {}).get("videoId"):
                    add(it.get("snippet") or {}, it["id"]["videoId"], "cambodia")
        except Exception as e:  # noqa: BLE001
            log.warning("Bayon Cambodia search failed %s: %s", q, e)
    return out


def editor_choices() -> dict | None:
    """What Mak showed or hid (post server). None = no answer: then nothing is cleaned up."""
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request("https://taprom.com/api/bayon", headers={"User-Agent": UA}), timeout=20).read())
    except Exception as e:  # noqa: BLE001
        log.warning("Bayon: the editor's choices could not be read: %s", e)
        return None


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"videos": {}, "channels": {}}


def run(cfg_all: dict, fetch=None, playable=None, short=None) -> dict:
    """Read every channel, keep the good videos in the library, and write docs/bayon.json."""
    from .watch import playable_here
    cfg = cfg_all.get("bayon") or {}
    playable = playable or playable_here
    short = short or is_short
    state = load_state()
    lib, chans = state.setdefault("videos", {}), state.setdefault("channels", {})
    now = _now()
    found = 0
    for ch in cfg.get("channels", []):
        if ch.get("disabled"):
            continue
        name = ch["name"]
        cid = ch.get("channel_id") or chans.get(name) or youtube_channel_id(ch)
        if not cid:
            log.warning("Bayon: channel not found: %s (%s) — check its @handle", name, ch.get("handle"))
            continue
        chans[name] = cid
        try:
            raw = fetch(cid) if fetch else fetch_feed(cid, pages=int(ch.get("api_pages", 1)))
        except Exception as e:  # noqa: BLE001
            log.warning("Bayon feed failed %s: %s", name, e)
            continue
        # playlists the editor chose (Mak, 12 Dec: RFI Khmer's science series): every video of them is in, as tier A
        found_pl = []
        for pl in ch.get("playlists", []) if os.environ.get("YOUTUBE_API_KEY") else []:
            pl = pl if isinstance(pl, dict) else {"id": pl}          # {id: PL…, topic: health} sets the playlist's topic
            pid = re.search(r"list=([\w-]+)", pl["id"]).group(1) if "list=" in pl["id"] else pl["id"]
            try:
                got = parse_channel(dict(ch, channel_id=cid, only_topic_words=False, topics=None, tier="A",
                                         topic=pl.get("topic", ch.get("topic"))), api_feed(cid, 4, pid), cfg)
                for v in got:
                    if pl.get("topic"):
                        v["topic"], v["pl_topic"] = pl["topic"], pl["topic"]
                found_pl += got
            except Exception as e:  # noqa: BLE001
                log.warning("Bayon playlist failed %s %s: %s", name, pid, e)
        for v in parse_channel(dict(ch, channel_id=cid), raw, cfg) + found_pl:
            old = lib.get(v["id"])
            if old:                                   # known video: refresh views only (a playlist video becomes tier A)
                old["views"] = max(old.get("views", 0), v["views"])
                if v["tier"] == "A":
                    old["tier"], old["playlist"] = "A", True
                if v.get("pl_topic"):
                    old["pl_topic"] = old["topic"] = v["pl_topic"]
                continue
            if v["tier"] == "A" and ch.get("tier") != "A":
                v["playlist"] = True
            if v["id"] in cfg.get("hide", []) or not playable(v["id"]):
                log.info("Bayon not playable/hidden %s", v["id"])
                continue
            v["short"] = short(v["id"])
            v["added"] = now.isoformat(timespec="seconds")
            lib[v["id"]] = v
            found += 1
    # 22 Dec (Mak): Skills — courses, daily skill searches, YouTube's popular list in Cambodia (PRIVATE first)
    courses = state.setdefault("courses", {})
    if os.environ.get("YOUTUBE_API_KEY"):
        day, half = now.date().isoformat(), now.hour // 12
        for ch in cfg.get("channels", []):
            if ch.get("disabled") or not (ch.get("courses") or ch.get("course_playlists")) or not chans.get(ch["name"]):
                continue
            if state.get("courses_day", {}).get(ch["name"]) == day:      # once a day per channel is plenty
                continue
            try:
                for c in find_courses(ch, chans[ch["name"]], cfg):
                    got = parse_channel(dict(ch, only_topic_words=False, topics=None, topic="skills", private=True),
                                        api_feed(chans[ch["name"]], 2, c["id"]), cfg)
                    if len(got) < 3:
                        continue
                    old = courses.get(c["id"], {})
                    courses[c["id"]] = {"id": c["id"], "title": c.get("title") or old.get("title") or got[0]["title"],
                                        "channel": ch["name"], "handle": ch.get("handle", ""), "lang": got[0]["lang"],
                                        "ids": [v["id"] for v in got]}
                    for v in got:
                        v.update(course=c["id"], pl_topic="skills", topic="skills", priv=True)
                        if v["id"] not in lib:
                            v["added"] = now.isoformat(timespec="seconds")
                            lib[v["id"]] = v
                            found += 1
                        else:
                            lib[v["id"]].update(course=c["id"], pl_topic="skills", topic="skills", priv=True)
                state.setdefault("courses_day", {})[ch["name"]] = day
            except Exception as e:  # noqa: BLE001
                log.warning("Bayon courses failed %s: %s", ch["name"], e)
        if cfg.get("course_review") and state.get("courses_day", {}).get("review") != day:       # 27 Dec: Khmer teachers' courses, for Mak's review
            for c in cfg["course_review"]:
                try:
                    got = parse_channel({"name": c["channel"], "handle": "playlist?list=" + c["id"], "tier": "B", "lang": c.get("lang", "km"), "topic": "skills", "private": True},
                                        api_feed("UC", 2, c["id"]), dict(cfg, topic_words={}))
                except Exception as e:  # noqa: BLE001
                    log.warning("Bayon course for review failed %s: %s", c["id"], e)
                    continue
                if len(got) < 3:
                    continue
                courses[c["id"]] = {"id": c["id"], "title": c["title"], "channel": c["channel"], "handle": "playlist?list=" + c["id"], "lang": c.get("lang", "km"),
                                    "ids": [v["id"] for v in got], "review": True}
                for v in got:
                    v.update(course=c["id"], pl_topic="skills", topic="skills", priv=True, short=False)
                    if v["id"] not in lib:
                        lib[v["id"]] = dict(v, added=now.isoformat(timespec="seconds"))
                        found += 1
            state.setdefault("courses_day", {})["review"] = day
        if state.get("trended") != day and (cfg.get("trend_songs") or cfg.get("cambodia_search")):
            chart: list[str] = []
            fresh = trending(cfg, chart=chart)
            if chart:
                keep = (now - timedelta(days=40)).strftime("%Y-%m-%d")
                state["song_chart"] = {**{d: x for d, x in state.get("song_chart", {}).items() if d > keep}, now.strftime("%Y-%m-%d"): chart}
                state["chart_at"] = now.isoformat(timespec="seconds")
            for v in fresh:
                if v["id"] in lib:
                    lib[v["id"]]["views"] = max(lib[v["id"]].get("views", 0), v["views"])
                elif v["id"] not in cfg.get("hide", []):
                    lib[v["id"]] = dict(v, tier="B", lang="km" if is_khmer(v["title"]) else "en", priv=True, pl_topic=v["topic"], short=False if v["topic"] == "songs" else short(v["id"]),
                                        added=now.isoformat(timespec="seconds"))
                    found += 1
            if fresh:
                state["trended"] = day
                ch = editor_choices()                             # songs and Cambodia videos that nobody showed for 30 days leave the review list
                if ch is not None:
                    old = (now - timedelta(days=int(cfg.get("trend_days", 30)))).isoformat(timespec="seconds")
                    for v in [v for v in lib.values() if v.get("found") == "trend" and v.get("added", "") < old and v["id"] not in ch.get("show", []) and v["id"] not in cfg.get("chart_show", [])]:
                        lib.pop(v["id"], None)
        elif cfg.get("trend_songs"):                           # later runs of the day: a song that is new on the chart waits for Mak at once
            for v in trending(cfg, songs_only=True):
                if v["id"] not in lib and v["id"] not in cfg.get("hide", []):
                    lib[v["id"]] = dict(v, tier="B", lang="km" if is_khmer(v["title"]) else "en", priv=True, pl_topic="songs", short=False, added=now.isoformat(timespec="seconds"))
                    found += 1
        if cfg.get("trend_songs"):
            chart_now(state, lib, now)
        if state.get("searched") != day and cfg.get("skills_search"):
            for v in search_skills(cfg):
                if v["id"] in lib or v["id"] in cfg.get("hide", []) or skip_reason(v["title"], v["desc"], cfg, "skills"):
                    continue
                lang = "km" if is_khmer(v["title"]) else "en"
                lib[v["id"]] = dict(v, tier="B", lang=lang, views=0, priv=True, found="search", pl_topic=v["topic"],
                                    added=now.isoformat(timespec="seconds"))
                found += 1
            state["searched"] = day
        if state.get("popular_at") != f"{day}/{half}":
            try:
                fit, watching = popular_kh(cfg)
                for v in fit:
                    if v["id"] in lib or v["id"] in cfg.get("hide", []):
                        continue
                    lib[v["id"]] = dict(v, tier="B", lang="km" if is_khmer(v["title"]) else "en", priv=True, found="popular",
                                        pl_topic=v["topic"], added=now.isoformat(timespec="seconds"))
                    found += 1
                state["watching"] = {"at": now.isoformat(timespec="seconds"), "videos": watching[:30]}
                state["popular_at"] = f"{day}/{half}"
            except Exception as e:  # noqa: BLE001
                log.warning("Bayon popular list failed: %s", e)
    # optional: the YouTube API adds length / kids' flag / embeddable for new videos (22 Dec: and 👍 for older ones)
    # 27 Dec: 1 unit per 50 videos; finds for Mak come before the lessons of a new course (1,000 lessons once left no room for the songs)
    new_ids = (sorted([k for k, v in lib.items() if "secs" not in v], key=lambda k: bool(lib[k].get("course")))[:2000] + [k for k, v in lib.items() if "secs" in v and "likes" not in v][:250])
    for vid, d in api_details(new_ids).items():
        v = lib.get(vid)
        if not v:
            continue
        if (d["kids"] and not v.get("course")) or not d["embed"]:       # 27 Dec: a school course of the ministry may be "for kids" (Grade 1 maths)
            lib.pop(vid, None)
            continue
        v.update(secs=d["secs"], views=max(v.get("views", 0), d["views"]), likes=d.get("likes", 0))
        if v.get("short") is None:
            v["short"] = d["secs"] <= 180
    # topics are worked out again on every run, so a better word list re-sorts the whole library (12 Dec)
    chcfg = {c["name"]: c for c in cfg.get("channels", [])}
    review_ids = {c["id"] for c in cfg.get("course_review", [])}
    live_courses = {c for c, x in courses.items() if (c in review_ids if x.get("review") else chcfg.get(x["channel"]) and not chcfg[x["channel"]].get("disabled"))}
    for vid in cfg.get("hide", []):                           # 27 Dec: `hide` also takes a video out that is already in
        lib.pop(vid, None)
    for v in list(lib.values()):
        if v.get("found") or v.get("course"):                 # 22 Dec: search / popular suggestions and course lessons
            if v.get("course") and v["course"] not in live_courses:
                lib.pop(v["id"], None)
            elif skip_reason(v.get("title", ""), v.get("desc", ""), cfg, v.get("topic")):
                lib.pop(v["id"], None)
            continue
        ch = chcfg.get(v.get("channel"))
        if not ch or ch.get("disabled"):                      # a channel taken off the list leaves Bayon with its videos
            lib.pop(v["id"], None)
            continue
        if skip_reason(v.get("title", ""), v.get("desc", ""), cfg, v.get("topic")):   # a word added to the skip lists
            lib.pop(v["id"], None)                                                    # also clears old videos
            continue
        v["tier"] = "A" if v.get("playlist") else ch.get("tier", "B")      # a channel moved A↔B moves its videos too
        if ch.get("private"):
            v["priv"] = True
        else:
            v.pop("priv", None)
        if v.get("pl_topic"):
            v["topic"] = v["pl_topic"]
            continue
        if v.get("playlist"):
            v["topic"] = topic_of(f"{v.get('title', '')} {v.get('desc', '')[:300]}", cfg.get("topic_words", {}), ch.get("topic"))
            continue
        v["topic"] = topic_of(f"{v.get('title', '')} {v.get('desc', '')[:300]}", words_for(ch, cfg), None if ch.get("only_topic_words") else ch.get("topic"))
        if ch.get("only_topic_words") and any(has_word(v.get("title", "").lower(), w) for w in cfg.get("news_words", [])):
            v["topic"] = None
        if not v["topic"]:
            lib.pop(v["id"], None)
    # library size: keep the best ones (knowledge does not expire)
    cap = int(cfg.get("library_max", 1500))
    for v in lib.values():
        v["score"] = score(v, now)
    # 16 Dec: Khmer videos (any tier) have their OWN room, so new English channels can never push them out of the
    # library or the site (Khmer-first site)
    cap_b = int(cfg.get("library_max_km", 900))
    a_all = [v for v in lib.values() if v.get("lang") != "km" and not v.get("priv")]
    b_all = [v for v in lib.values() if v.get("lang") == "km" and not v.get("priv")]
    p_all = [v for v in lib.values() if v.get("priv")]            # 22 Dec: private Skills have their own room
    cap_p = int(cfg.get("skills_library_max", 2500))
    if len(a_all) > cap or len(b_all) > cap_b or len(p_all) > cap_p:
        keep_c = [v for v in p_all if v.get("course")]
        keep = (sorted(a_all, key=lambda v: v["score"], reverse=True)[:cap]
                + sorted(b_all, key=lambda v: v["score"], reverse=True)[:cap_b]
                + keep_c + sorted([v for v in p_all if not v.get("course")], key=lambda v: v["score"], reverse=True)[:max(0, cap_p - len(keep_c))])
        state["videos"] = lib = {v["id"]: v for v in keep}
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    # best first, at most `per_channel` from one channel so no channel fills the page
    # and at most `per_channel_topic` per channel and topic (RFI's health series gets room next to its science)
    # Khmer videos first, up to `site_max_km`; the others fill the rest up to `site_max` (16 Dec: same total, Khmer kept)
    show, per, pert = [], {}, {}
    site_max, site_max_km = int(cfg.get("site_max", 500)), int(cfg.get("site_max_km", 300))
    ranked = sorted([v for v in lib.values() if not v.get("priv")], key=lambda v: v["score"], reverse=True)
    def topics_first(vids: list[dict]) -> list[dict]:
        """Every topic gets its best `topic_min` first, so no Bayon chip goes empty (16 Dec: sport, tech), then the rest."""
        first, seen = [], {}
        for v in vids:
            if seen.get(v.get("topic"), 0) < int(cfg.get("topic_min", 20)):
                seen[v.get("topic")] = seen.get(v.get("topic"), 0) + 1
                first.append(v)
        ids = {v["id"] for v in first}
        return first + [v for v in vids if v["id"] not in ids]
    for group, limit in ((topics_first([v for v in ranked if v.get("lang") == "km"]), site_max_km),
                         (topics_first([v for v in ranked if v.get("lang") != "km"]), site_max)):
        n = 0
        for v in group:
            if n >= limit or len(show) >= site_max:
                break
            k = (v["channel"], v.get("topic"))
            if per.get(v["channel"], 0) >= int(cfg.get("per_channel", 100)) or pert.get(k, 0) >= int(cfg.get("per_channel_topic", 40)):
                continue
            per[v["channel"]] = per.get(v["channel"], 0) + 1
            pert[k] = pert.get(k, 0) + 1
            show.append(v)
            n += 1
    show.sort(key=lambda v: v["score"], reverse=True)
    # no "desc" on the site (16 Dec): the page never shows it — it stays in the library for topics (−~90 kB)
    fields = ("id", "title", "channel", "handle", "tier", "lang", "topic", "published", "views", "short", "secs", "score")
    out = {"updated": now.isoformat(timespec="seconds"), "videos": [{k: v.get(k) for k in fields if v.get(k) is not None} for v in show]}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    write_skills(state, cfg, now, fields)
    log.info("Bayon: %d new videos, %d in the library, %d on the site", found, len(lib), len(show))
    return out


def write_skills(state: dict, cfg: dict, now: datetime, fields: tuple) -> None:
    """docs/bayon-courses.json (courses, lessons in order) and docs/bayon-life.json (skill videos, songs, Cambodia, what people watch)."""
    lib = state.get("videos", {})
    courses = []
    reviewed = {c["id"] for c in cfg.get("course_review", [])}
    for c in state.get("courses", {}).values():
        if c.get("review") and c["id"] not in reviewed:
            continue
        lessons = [lib[i] for i in c["ids"] if i in lib]
        if len(lessons) >= 3:
            courses.append({"id": c["id"], "title": c["title"], "channel": c["channel"], "handle": c["handle"], "lang": c["lang"], **({"r": 1} if c.get("review") else {}),
                            "lessons": [{k: v.get(k) for k in ("id", "title", "secs") if v.get(k) is not None} for v in lessons]})
    courses.sort(key=lambda c: (c["lang"] != "km", -len(c["lessons"])))
    # 27 Dec 14:50 (Mak: "release all skill videos and new suggestions"): what was in the list at `skills_released` is public; a trusted (A) channel's new
    # videos are public at once; everything found later waits for him (r = 1) in «🔒 Skills». A video YouTube gives no length for (removed) is not shown.
    rel, groups = str(cfg.get("skills_released") or ""), {q["q"]: q.get("g") for q in cfg.get("skills_search", []) if isinstance(q, dict)}
    life, per = [], {}
    # 28 Dec 21:52 (Mak: "if the same video exists in Courses, leave it empty at the Life Skills"): c = the courses that have this video as a lesson.
    # The page leaves it out of Life skills as soon as readers can see one of them (r = 1: a course waiting for his «បង្ហាញ» does not count yet).
    shown = courses[: int(cfg.get("courses_site_max", 60))]
    lesson_of: dict[str, list] = {}
    for c in shown:
        for x in c["lessons"]:
            lesson_of.setdefault(x["id"], []).append({"id": c["id"], **({"r": 1} if c.get("r") else {})})
    charts, sdays = state.get("song_chart", {}), int(cfg.get("song_days", 7))
    week, month = song_ranks(charts, now, sdays), set(song_ranks(charts, now, 30))
    place = {i: n for n, i in enumerate(week + [i for i in song_ranks(charts, now, 30) if i not in week], 1)}
    today = {i: n for n, i in enumerate(charts[max(charts)], 1)} if charts else {}      # 1 Jan 2027 21:40 (Mak): #1, #2… = the real place in the newest chart
    month_ago = (now - timedelta(days=30)).isoformat(timespec="seconds")
    for v in sorted([v for v in lib.values() if v.get("priv") and not v.get("course")], key=lambda v: v.get("score", 0), reverse=True):
        if not v.get("secs"):
            continue
        wait = v["id"] not in cfg.get("chart_show", []) and (v.get("found") == "trend" or not (rel and v.get("added", "9") <= rel) and (bool(v.get("found")) or v.get("tier") != "A"))
        if v["topic"] == "songs" and v.get("found") == "trend" and v["id"] not in month and v.get("added", "") < month_ago:
            continue                                         # a month without a place in the Cambodia chart: no longer "most listened"
        k = (v["topic"] if v.get("found") else "channels", wait)
        if per.get(k, 0) >= int(cfg.get("life_max", 300)):
            continue
        per[k] = per.get(k, 0) + 1
        x = {k2: v.get(k2) for k2 in ("id", "title", "channel", "lang", "topic", "published", "views", "short", "secs") if v.get(k2) is not None}
        x.update(title=html.unescape(v["title"]), published=str(v.get("published", ""))[:10], handle=v.get("handle") or ("channel/" + v["cid"] if v.get("cid") else ""),
                 tier="B" if wait else "A", topic=v["topic"] if v.get("found") == "trend" else "skills",
                 g=v["topic"] if v.get("found") == "trend" else (v.get("g") or groups.get(v.get("q")) or "other") if v.get("found") else "moeys" if v.get("lang") == "km" else "en", **({"r": 1} if wait else {}))
        if v["id"] in lesson_of:
            x["c"] = lesson_of[v["id"]]
        if v["topic"] == "songs" and v["id"] in today:
            x["rk"] = today[v["id"]]
        elif v["topic"] == "songs" and v["id"] in place:
            x["wk"] = place[v["id"]]                         # not in the chart any more: under «hits of the last days», without a number
        life.append(x)
    out = {"updated": now.isoformat(timespec="seconds"), "courses": shown}
    chart_info = {"chart_at": state.get("chart_at") or "", "chart_n": len(today)}
    on_page, names = {x["id"] for x in life}, state.get("chart_names") or {}
    chart_info["chart_out"] = [{"id": i, "rk": n, "title": chart_name(names[i], cfg)} for i, n in today.items() if i not in on_page and names.get(i)]   # 1 Jan 22:25 (Mak): name the songs we do not show
    LIFE_OUT.write_text(json.dumps({"updated": out["updated"], "song_days": min(sdays, max(1, len(charts))), **chart_info, "videos": life, "watching": state.get("watching", {})}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 1 Jan 2027 (Mak): the song player in the left bar: only the songs, in their own small file, same order as the tab «ចម្រៀង»
    songs = sorted((x for x in life if x["topic"] == "songs"), key=lambda x: x["published"], reverse=True)
    songs.sort(key=lambda x: x.get("rk") or 100 + x.get("wk", 900))
    (LIFE_OUT.parent / "songs.json").write_text(json.dumps({"updated": out["updated"], **chart_info,
        "songs": [{k: x[k] for k in ("id", "title", "channel", "secs", "r", "rk") if k in x} for x in songs]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 22 Dec 20:25 (Mak: "go ahead with courses"): the COURSES are public — readers get only them, in their own file
    COURSES_OUT.write_text(json.dumps({"updated": out["updated"], "courses": out["courses"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def public_service(api=None, short=None) -> int:
    """27 Dec (Mak): docs/bayon-public.json = the videos of public_service.yaml with YouTube's own title, length, date and views. A video that is
    removed, private, not embeddable, blocked in Cambodia or for children leaves by itself. If YouTube does not answer, the file stays as it is."""
    import yaml
    groups = yaml.safe_load(PUBLIC_LIST.read_text(encoding="utf-8"))["groups"]
    want = [v if isinstance(v, dict) else {"id": v} for g in groups for v in g["videos"]]
    try:
        old = {v["id"]: v for g in json.loads(PUBLIC_OUT.read_text(encoding="utf-8"))["groups"] for v in g["videos"]}
    except Exception:  # noqa: BLE001
        old = {}
    if api is None and not os.environ.get("YOUTUBE_API_KEY"):
        return 0
    got = {}
    try:
        for i in range(0, len(want), 50):
            for it in (api or yt_api)("videos", part="snippet,contentDetails,status,statistics", id=",".join(v["id"] for v in want[i:i + 50])).get("items") or []:
                got[it["id"]] = it
    except Exception as e:  # noqa: BLE001
        log.warning("Public service videos: YouTube did not answer: %s", e)
        return 0
    if not got:
        return 0
    out, n = [], 0
    for g in groups:
        vids = []
        for w in g["videos"]:
            w = w if isinstance(w, dict) else {"id": w}
            it = got.get(w["id"]) or {}
            st, cd, sn = it.get("status") or {}, it.get("contentDetails") or {}, it.get("snippet") or {}
            region = cd.get("regionRestriction") or {}
            if not it or not st.get("embeddable", True) or st.get("privacyStatus") != "public" or st.get("madeForKids") or "KH" in region.get("blocked", []) \
                    or ("allowed" in region and "KH" not in region["allowed"]):
                log.warning("Public service video left out (removed or cannot play here): %s", w["id"])
                continue
            m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", cd.get("duration", ""))
            sh = old.get(w["id"], {}).get("short")
            if sh is None:
                sh = (short or is_short)(w["id"])
            vids.append({"id": w["id"], "title": re.sub("[\u200b\u200c\u200d]|\\s+$", "", sn.get("title", ""))[:200], "channel": sn.get("channelTitle", ""), "handle": "channel/" + sn.get("channelId", ""),
                         "tier": "A", "lang": w.get("lang", "km"), "topic": "public", "published": sn.get("publishedAt", "")[:10],
                         "views": int((it.get("statistics") or {}).get("viewCount") or 0), "secs": sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0, "short": bool(sh)})
        n += len(vids)
        if vids:
            out.append({"key": g["key"], "km": g["km"], "en": g["en"], "videos": vids})
    PUBLIC_OUT.write_text(json.dumps({"updated": _now().isoformat(timespec="seconds"), "groups": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log.info("Public service: %d of %d videos on the site", n, len(want))
    return n


def check(cfg_all: dict) -> str:
    """Which channels resolve (for the editor: wrong @handles show here)."""
    lines = []
    for ch in (cfg_all.get("bayon") or {}).get("channels", []):
        cid = ch.get("channel_id") or youtube_channel_id(ch)
        lines.append(f"{'✅' if cid else '❌'} {ch['tier']} {ch['name']} {ch.get('handle', '')} → {cid or 'NOT FOUND'}")
    return "\n".join(lines)
