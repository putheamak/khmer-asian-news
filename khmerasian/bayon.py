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
STATE = ROOT / "data" / "bayon.json"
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
    """The topic words a channel may match: all of them, or only its `topics:` (RFI Khmer: space and science)."""
    w = cfg.get("topic_words", {})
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
                    "views": views})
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
            out[it["id"]] = {"secs": secs, "kids": bool(st.get("madeForKids")), "embed": st.get("embeddable", True),
                             "views": int(it.get("statistics", {}).get("viewCount") or 0)}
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
    # knowledge does not go stale (12 Dec): age costs at most 1 point; Khmer first on a Khmer-first site
    return round((2.0 if v.get("tier") == "A" else 0.0) + (1.0 if v.get("lang") == "km" else 0.0)
                 + math.log10(1 + per_day) - min(age_days, 730) / 730, 3)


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
    # optional: the YouTube API adds length / kids' flag / embeddable for new videos
    new_ids = [k for k, v in lib.items() if "secs" not in v][:200]
    for vid, d in api_details(new_ids).items():
        v = lib.get(vid)
        if not v:
            continue
        if d["kids"] or not d["embed"]:
            lib.pop(vid, None)
            continue
        v.update(secs=d["secs"], views=max(v.get("views", 0), d["views"]))
        if v.get("short") is None:
            v["short"] = d["secs"] <= 180
    # topics are worked out again on every run, so a better word list re-sorts the whole library (12 Dec)
    chcfg = {c["name"]: c for c in cfg.get("channels", [])}
    for v in list(lib.values()):
        ch = chcfg.get(v.get("channel"))
        if not ch or ch.get("disabled"):                      # a channel taken off the list leaves Bayon with its videos
            lib.pop(v["id"], None)
            continue
        if skip_reason(v.get("title", ""), v.get("desc", ""), cfg, v.get("topic")):   # a word added to the skip lists
            lib.pop(v["id"], None)                                                    # also clears old videos
            continue
        v["tier"] = "A" if v.get("playlist") else ch.get("tier", "B")      # a channel moved A↔B moves its videos too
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
    a_all = [v for v in lib.values() if v.get("lang") != "km"]
    b_all = [v for v in lib.values() if v.get("lang") == "km"]
    if len(a_all) > cap or len(b_all) > cap_b:
        keep = (sorted(a_all, key=lambda v: v["score"], reverse=True)[:cap]
                + sorted(b_all, key=lambda v: v["score"], reverse=True)[:cap_b])
        state["videos"] = lib = {v["id"]: v for v in keep}
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    # best first, at most `per_channel` from one channel so no channel fills the page
    # and at most `per_channel_topic` per channel and topic (RFI's health series gets room next to its science)
    # Khmer videos first, up to `site_max_km`; the others fill the rest up to `site_max` (16 Dec: same total, Khmer kept)
    show, per, pert = [], {}, {}
    site_max, site_max_km = int(cfg.get("site_max", 500)), int(cfg.get("site_max_km", 300))
    ranked = sorted(lib.values(), key=lambda v: v["score"], reverse=True)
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
    log.info("Bayon: %d new videos, %d in the library, %d on the site", found, len(lib), len(show))
    return out


def check(cfg_all: dict) -> str:
    """Which channels resolve (for the editor: wrong @handles show here)."""
    lines = []
    for ch in (cfg_all.get("bayon") or {}).get("channels", []):
        cid = ch.get("channel_id") or youtube_channel_id(ch)
        lines.append(f"{'✅' if cid else '❌'} {ch['tier']} {ch['name']} {ch.get('handle', '')} → {cid or 'NOT FOUND'}")
    return "\n".join(lines)
