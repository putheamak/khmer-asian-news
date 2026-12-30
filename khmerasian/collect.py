"""Collect headlines from four kinds of source:

1. Google News searches (Khmer and English), built from the `google_news` list in config.yaml
2. Direct RSS feeds of outlets (`feeds`)
3. Public Telegram channels of outlets (`telegram_channels`), read from the channel's public web preview
   + YouTube channels of Khmer TV (`youtube_channels`), read from YouTube's public video feed
4. Facebook tips (tips.yaml): Facebook posts the editor saw going viral, pasted in by hand

Facebook itself is not read automatically: Meta does not allow it without an approved app, and scraping it
breaks Meta's terms. The tip line is the legal way to bring Facebook signals into the radar.
"""
from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import feedparser

from .common import load_yaml, log, short_hash
from .text import is_khmer

UA = "KhmerAsianNews/1.0 (+https://github.com/putheamak/khmer-asian-news)"
TAG_RE = re.compile(r"<[^>]+>")


def clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", text or "", flags=re.I)
    return re.sub(r"[ \t\r\f\v]+", " ", html.unescape(TAG_RE.sub(" ", text))).strip()


def _published(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime.fromtimestamp(time.mktime(t), tz=timezone.utc)
    return None


EDITIONS = {"us": "&hl=en-US&gl=US&ceid=US:en", "kh": "&hl=km&gl=KH&ceid=KH:km", "sg": "&hl=en-SG&gl=SG&ceid=SG:en"}


def google_news_url(q: str, when: str = "2d", edition: str = "us") -> str:
    query = f"{q} when:{when}" if when else q
    return "https://news.google.com/rss/search?q=" + urllib.parse.quote_plus(query) + EDITIONS.get(edition, EDITIONS["us"])


def parse_feed(feed: dict, max_age_hours: int = 48, raw: bytes | str | None = None) -> list[dict]:
    """Read one RSS feed. `raw` lets tests pass a saved copy instead of downloading."""
    try:
        parsed = feedparser.parse(raw if raw is not None else feed["url"], agent=UA)
    except Exception as e:  # noqa: BLE001
        log.warning("Feed failed %s: %s", feed["name"], e)
        return []
    if parsed.get("bozo") and not parsed.entries:
        log.warning("Feed unreadable %s: %s", feed["name"], parsed.get("bozo_exception"))
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    items = []
    for e in parsed.entries:
        pub = _published(e)
        if pub and pub < cutoff:
            continue
        title = clean(e.get("title", ""))
        source = feed["name"]
        if "news.google.com" in feed.get("url", "") and " - " in title:      # "Headline - Publisher"
            title, source = title.rsplit(" - ", 1)
        title = title.split("\n")[0].strip()
        if len(title) > 200:                   # e.g. a whole Facebook post indexed by Google News
            title = title[:197].rsplit(" ", 1)[0] + "…"
        if not title:
            continue
        summary = clean(e.get("summary", ""))[:600]
        if "news.google.com" in feed.get("url", ""):
            summary = ""       # Google News summaries bundle other outlets' headlines: misleading for grouping
        items.append({
            "id": short_hash(e.get("link", "") + title), "title": title, "summary": summary,
            "link": e.get("link", ""), "source": source.strip(), "feed": feed["name"],
            "lang": "km" if is_khmer(title) else feed.get("lang", "en"),
            "published": pub.isoformat() if pub else None, "topic_hint": feed.get("topic"), "origin": "news",
        })
    log.info("%-44s %3d items", feed["name"][:44], len(items))
    return items


# ---------- Telegram public channels ----------
TG_MSG = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)
TG_POST = re.compile(r'data-post="([^"]+)"')
TG_TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
TG_TIME = re.compile(r'<time[^>]*datetime="([^"]+)"')


def parse_telegram(channel: dict, page: str, max_age_hours: int = 48) -> list[dict]:
    """Turn the public web preview of a Telegram channel (https://t.me/s/<name>) into headlines.
    The first line of each post is used as its headline."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    items = []
    for block in TG_MSG.findall(page):
        post, text, when = TG_POST.search(block), TG_TEXT.search(block), TG_TIME.search(block)
        if not (post and text):
            continue
        body = clean(text.group(1))
        lines = [ln.strip() for ln in body.split("\n") if len(ln.strip()) > 15 and not ln.strip().startswith(("#", "http"))]
        if not lines:
            continue
        title = lines[0][:200]
        pub = None
        if when:
            try:
                pub = datetime.fromisoformat(when.group(1).replace("Z", "+00:00"))
            except ValueError:
                pub = None
        if pub and pub < cutoff:
            continue
        link = f"https://t.me/{post.group(1)}"
        media = ("video" if ("tgme_widget_message_video" in block or "message_video_player" in block)
                 else "photo" if "tgme_widget_message_photo" in block else None)
        items.append({
            "id": short_hash(link), "title": title, "summary": " ".join(lines[1:3])[:600], "link": link,
            "source": channel.get("outlet") or channel["name"], "feed": f"Telegram – {channel['name']}",
            "lang": "km" if is_khmer(title) else channel.get("lang", "en"),
            "published": pub.isoformat() if pub else None, "topic_hint": channel.get("topic"), "origin": "telegram",
            "media": media,
        })
    return items


def fetch_telegram(channel: dict, max_age_hours: int = 48) -> list[dict]:
    handle = channel["handle"].lstrip("@").split("/")[-1]
    url = f"https://t.me/s/{handle}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        log.warning("Telegram channel failed %s: %s", handle, e)
        return []
    items = parse_telegram(channel, page, max_age_hours)
    log.info("%-44s %3d items", f"Telegram – {channel['name']}"[:44], len(items))
    return items


def telegram_diag(channel: dict) -> str:
    """Why a channel gives no headlines: page, number of posts, posts with text, newest post."""
    handle = channel["handle"].lstrip("@").split("/")[-1]
    try:
        req = urllib.request.Request(f"https://t.me/s/{handle}", headers={"User-Agent": UA})
        page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return f"page did not load: {e}"
    if "tgme_channel_info" not in page and "tgme_widget_message" not in page:
        return "no public preview: private channel, a bot, or a person, not a public channel"
    blocks = TG_MSG.findall(page)
    texts = sum(1 for b in blocks if TG_TEXT.search(b))
    times = sorted(m.group(1)[:10] for b in blocks if (m := TG_TIME.search(b)))
    return f"{len(blocks)} posts, {texts} with text, newest {times[-1] if times else 'unknown'}"


# ---------- YouTube channels ----------
YT_ID = re.compile(r'(?:youtube\.com/channel/|"externalId":"|"channelId":")(UC[\w-]{22})')


def youtube_channel_id(channel: dict) -> str | None:
    """The channel's UC… id: from config, or looked up once from its @handle page."""
    if channel.get("channel_id"):
        return channel["channel_id"]
    handle = (channel.get("handle") or "").strip().lstrip("@").split("/")[-1]
    if not handle:
        return None
    try:
        req = urllib.request.Request(f"https://www.youtube.com/@{urllib.parse.quote(handle)}",
                                     headers={"User-Agent": UA, "Accept-Language": "en"})
        page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        log.warning("YouTube handle failed %s: %s", handle, e)
        return None
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page) \
        or re.search(r'"externalId":"(UC[\w-]{22})"', page) or YT_ID.search(page)
    return m.group(1) if m else None


def youtube_diag(cid: str) -> str:
    """What YouTube's feed returns for a channel id: status, number of videos, newest date."""
    try:
        req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": UA})
        raw = urllib.request.urlopen(req, timeout=25).read()
    except Exception as e:  # noqa: BLE001
        return f"feed error: {e}"
    p = feedparser.parse(raw)
    dates = sorted(str(e.get("published", ""))[:10] for e in p.entries)
    return f"id {cid}: {len(p.entries)} in feed, newest {dates[-1] if dates else 'none'}, title '{p.feed.get('title', '')}'"


def parse_youtube(channel: dict, raw: bytes | str, max_age_hours: int = 48) -> list[dict]:
    """A channel's public video feed. Each video is a headline and a 🎬 video to embed (with credit)."""
    feed = {"name": f"YouTube – {channel['name']}", "url": "", "lang": channel.get("lang", "km"),
            "topic": channel.get("topic")}
    items = parse_feed(feed, max_age_hours, raw=raw)
    # 22 Dec (Mak): the feed also says how many people watched each video → «📺 មាននៅលើ YouTube» signal on the radar
    views = {}
    try:
        for e in feedparser.parse(raw).entries:
            try:
                views[e.get("link", "")] = int((e.get("media_statistics") or {}).get("views") or 0)
            except (TypeError, ValueError):
                pass
    except Exception:  # noqa: BLE001
        pass
    for it in items:
        it.update(source=channel.get("outlet") or channel["name"], origin="youtube", media="video", summary="",
                  views=views.get(it.get("link", ""), 0))
    return items


def youtube_api_feed(cid: str) -> str | None:
    """The channel's 15 newest videos from YouTube's free official API, in the same form as its public feed (so the same rules read it).
    Used only when the public feed does not answer (30 Dec 2026). None = no key, or the API failed too."""
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key or not cid:
        return None

    def get(path: str, **q) -> dict:
        url = f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode({**q, "key": key})
        return json.loads(urllib.request.urlopen(url, timeout=25).read())
    try:
        vids = [i["snippet"] for i in get("playlistItems", part="snippet", maxResults=15, playlistId="UU" + cid[2:]).get("items") or []]
        vids = {s["resourceId"]["videoId"]: s for s in vids if s.get("title") not in ("Private video", "Deleted video")}
    except Exception as e:  # noqa: BLE001
        log.warning("YouTube API failed for %s: %s", cid, e)
        return None
    views = {}
    try:
        if vids:
            views = {v["id"]: v.get("statistics", {}).get("viewCount", 0) for v in get("videos", part="statistics", id=",".join(vids)).get("items") or []}
    except Exception as e:  # noqa: BLE001  (the titles are what matters)
        log.warning("YouTube API gave no view numbers for %s: %s", cid, e)
    rows = "".join(f'<entry><title>{html.escape(s["title"])}</title><link rel="alternate" href="https://www.youtube.com/watch?v={v}"/>'
                   f'<published>{html.escape(s.get("publishedAt") or "")}</published><media:group><media:community>'
                   f'<media:statistics views="{int(views.get(v) or 0)}"/></media:community></media:group></entry>' for v, s in vids.items())
    return ('<?xml version="1.0" encoding="UTF-8"?><feed xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">'
            f"<title>YouTube</title>{rows}</feed>")


def fetch_youtube(channel: dict, max_age_hours: int = 48, failed: list | None = None) -> list[dict]:
    """`failed`: the radar passes a list; a channel whose feed AND API did not answer is put there, to be asked once more later."""
    cid = youtube_channel_id(channel)
    if not cid:
        log.warning("YouTube channel not found: %s", channel["name"])
        return []
    try:
        req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": UA})
        raw = urllib.request.urlopen(req, timeout=25).read()
    except Exception as e:  # noqa: BLE001
        log.warning("YouTube feed failed %s: %s", channel["name"], e)
        raw = youtube_api_feed(cid) if failed is not None else None
        if raw is None:
            if failed is not None:
                failed.append(dict(channel, channel_id=cid))
            return []
        log.info("YouTube – %s: read from the official API instead", channel["name"])
    items = parse_youtube(channel, raw, max_age_hours)
    log.info("%-44s %3d items", f"YouTube – {channel['name']}"[:44], len(items))
    return items


# ---------- Facebook tip line ----------
def load_tips(max_age_days: int = 3) -> list[dict]:
    """Facebook posts the editor added to tips.yaml (by hand or with the 'Add a Facebook tip' workflow)."""
    tips = load_yaml("tips.yaml", {}) or {}
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    items = []
    for t in tips.get("tips") or []:
        if not t or not t.get("headline"):
            continue
        try:
            added = datetime.fromisoformat(str(t.get("added")).replace("Z", "+00:00"))
            if added.tzinfo is None:
                added = added.replace(tzinfo=timezone.utc)
        except ValueError:
            added = datetime.now(timezone.utc)
        if added < cutoff:
            continue
        items.append({
            "id": short_hash((t.get("link") or "") + t["headline"]), "title": t["headline"].strip(),
            "summary": (t.get("note") or "").strip(), "link": t.get("link") or "",
            "source": t.get("page") or "Facebook", "feed": "Facebook tip",
            "lang": "km" if is_khmer(t["headline"]) else "en", "published": added.isoformat(),
            "topic_hint": t.get("topic"), "origin": "tip",
        })
    log.info("%-44s %3d items", "Facebook tips", len(items))
    return items


def collect(cfg: dict) -> list[dict]:
    max_age = (cfg.get("radar") or {}).get("max_age_hours", 48)
    items: list[dict] = []
    for g in cfg.get("google_news") or []:
        feed = {"name": f"Google News – {g['name']}", "url": google_news_url(g["q"], g.get("when", "2d"), g.get("edition", "us")),
                "lang": g.get("lang", "en"), "topic": g.get("topic")}
        items += parse_feed(feed, max_age)
    for f in cfg.get("feeds") or []:
        items += parse_feed(f, f.get("max_age_hours", max_age))
    for c in cfg.get("telegram_channels") or []:
        if c.get("enabled", True):
            items += fetch_telegram(c, max_age)
    failed: list[dict] = []
    for y in cfg.get("youtube_channels") or []:
        if y.get("enabled", True):
            items += fetch_youtube(y, max_age, failed)
    # 30 Dec 2026 (Mak: "please go ahead"): at 14:47 YouTube's feeds often answer 503. First its official API (free), then ONE more try after a pause.
    # No Gemini call is made here.
    if failed:
        wait = int((cfg.get("radar") or {}).get("youtube_retry_seconds", 180))
        log.info("YouTube: %d channel(s) did not answer, asked once more in %d seconds", len(failed), wait)
        time.sleep(wait)
        again: list[dict] = []
        for y in failed:
            items += fetch_youtube(y, max_age, again)
        log.info("YouTube: %d of %d answered the second time", len(failed) - len(again), len(failed))
    items += load_tips((cfg.get("radar") or {}).get("tip_max_age_days", 3))
    seen, out = set(), []
    for it in items:                       # the same article found by two searches counts once
        k = it["link"] or it["id"]
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    log.info("Headlines collected: %d", len(out))
    return out


def feedcheck(cfg: dict, probe: bool = False) -> str:
    """How many headlines each source gives right now (written to data/feedcheck.md)."""
    rows = ["# Source check", "", "| Source | Headlines |", "|---|---|"]
    for g in cfg.get("google_news") or []:
        f = {"name": g["name"], "url": google_news_url(g["q"], g.get("when", "2d"), g.get("edition", "us")), "lang": g.get("lang")}
        rows.append(f"| Google News – {g['name']} | {len(parse_feed(f, 72))} |")
    for f in cfg.get("feeds") or []:
        rows.append(f"| {f['name']} | {len(parse_feed(f, 72))} |")
    for c in cfg.get("telegram_channels") or []:
        if c.get("enabled", True) is False:
            rows.append(f"| Telegram – {c['name']} | off |")
            continue
        n = len(fetch_telegram(c, 72))
        rows.append(f"| Telegram – {c['name']} | {n}{'' if n else ' (' + telegram_diag(c) + ')'} |")
    for y in cfg.get("youtube_channels") or []:
        if y.get("enabled", True) is False:
            rows.append(f"| YouTube – {y['name']} | off |")
            continue
        cid = youtube_channel_id(y)
        n = len(fetch_youtube(dict(y, channel_id=cid), 72)) if cid else 0
        why = "" if n else (" (channel not found: check the handle)" if not cid else f" (no videos in 3 days; id {cid})")
        rows.append(f"| YouTube – {y['name']} | {n}{why} |")
    if (cfg.get("watch") or {}).get("channels"):
        from .watch import check
        rows.append(check(cfg))
    if probe:                       # which way of searching Google News in Khmer gives results
        rows += ["", "## Khmer search formats", "", "| Query | Edition | when | Headlines |", "|---|---|---|---|"]
        for q in ["កម្ពុជា", "ភ្នំពេញ", "អាស៊ាន", "ថៃ", "វៀតណាម", "ខ្មែរ", "សៀមរាប", "ក្រសួង", "ចិន", "អាមេរិក",
                  "កម្ពុជា OR ភ្នំពេញ", "កម្ពុជា អង្ករ", "កម្ពុជា ទេសចរ", "site:freshnewsasia.com", "site:kohsantepheapdaily.com.kh"]:
            for ed in ("us",):
                for when in ("2d",):
                    n = len(parse_feed({"name": f"probe {q} {ed} {when}", "url": google_news_url(q, when, ed), "lang": "km"}, 24 * 30))
                    rows.append(f"| {q} | {ed} | {when or '-'} | {n} |")
    text = "\n".join(rows) + "\n"
    from .common import DATA
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "feedcheck.md").write_text(text, encoding="utf-8")
    return text
