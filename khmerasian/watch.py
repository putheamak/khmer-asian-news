"""Watch tonight: evening picks of drama episodes and films from OFFICIAL channels of the rights holders.

No AI. Every evening (before 19:00 Cambodia time) it reads the YouTube feeds of the channels in config `watch`,
picks the newest full episodes (Khmer-made first, one per channel before a second), and writes docs/watch.json.
The website shows the picks from 19:00. Videos play in YouTube's own player (embed), so views stay with the
channel. Nothing is downloaded or re-hosted.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

from .collect import fetch_youtube, youtube_channel_id, youtube_diag
from .common import ROOT, log
from .text import hits

KH = timezone(timedelta(hours=7))
EPISODE = re.compile(r"(ភាគ|\bEP\.?\s*\d|\bEpisode\b|\bEnd\b|ភាគបញ្ចប់)", re.I)
OUT = ROOT / "docs" / "watch.json"


def video_id(link: str) -> str | None:
    m = re.search(r"(?:v=|/shorts/|youtu\.be/|/embed/)([\w-]{11})", link or "")
    return m.group(1) if m else None


def _age(c: dict) -> float:
    try:
        return -datetime.fromisoformat(c["published"]).timestamp()
    except (TypeError, ValueError, KeyError):
        return 0.0


def series(title: str) -> str:
    """'Apple Colada 06/30 | …' and 'Apple Colada 05/30 | …' are one series."""
    head = re.split(r"[|｜]", title)[0]
    head = re.sub(r"\[[^\]]*\]|\bEP\.?\s*\d+|\bEpisode\s*\d+|ភាគទី\s*[\d០-៩]+|\d{1,3}\s*/\s*\d{1,3}|ភាគបញ្ចប់|\bEnd\b", " ", head, flags=re.I)
    return re.sub(r"\s+", " ", head).strip(" -–:").lower()


def show_name(title: str) -> str:
    """Series name for the site: no [ENG SUB], no episode number, nothing after '|'."""
    head = re.split(r"[|｜]", title)[0]
    head = re.sub(r"\[[^\]]*\]|\bEP\.?\s*\d+|\bEpisode\s*\d+|ភាគទី\s*[\d០-៩]+|\d{1,3}\s*/\s*\d{1,3}", " ", head, flags=re.I)
    return re.sub(r"\s+", " ", head).strip(" -–:")


def choose(cands: list[dict], n: int, skip_words: list[str], hide: list[str] | None = None) -> list[dict]:
    """Full episodes/films only (no Shorts). Khmer-made first, then full episodes, then newest.
    One episode per series (the newest), and one per channel before a second from the same channel."""
    hidden = {video_id(h) or h for h in hide or []}
    ok = [c for c in cands if c.get("id") and c["id"] not in hidden and "/shorts/" not in c["link"]
          and not hits(skip_words, c["title"])]
    ok.sort(key=lambda c: (not c["khmer_made"], not c["episode"], c.get("rank", 5), _age(c)))   # rank: Hollywood first (9 Dec)
    newest, shows = [], set()
    for c in ok:                                    # newest episode of each series only
        k = series(c["title"])
        if k not in shows:
            shows.add(k)
            newest.append(c)
    picked, seen = [], set()
    for c in newest:                                # first pass: one per channel
        if len(picked) < n and c["channel"] not in seen:
            picked.append(c)
            seen.add(c["channel"])
    for c in newest:                                # then fill up with other series
        if len(picked) < n and c not in picked:
            picked.append(c)
    return picked


KH_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
EP_PATTERNS = [re.compile(p, re.I) for p in (
    r"(?<![\d/])(\d{1,3})\s*/\s*(\d{1,3})(?![\d/])",     # TVB: 06/30
    r"\bEP\.?\s*(\d{1,3})\b", r"\bEpisode\s*(\d{1,3})\b", r"ភាគទី\s*(\d{1,3})", r"ភាគ\s*(\d{1,3})")]
MULTI = re.compile(r"(?:EP\.?|ភាគ(?:ទី)?)\s*\d+\s*[-–~]\s*\d+", re.I)   # "EP1-5" compilations are not episodes
STATE = ROOT / "data" / "watch_series.json"


def episode_no(title: str) -> tuple[int, int | None] | None:
    """(episode, total) from a title, or None. Khmer digits work too."""
    t = title.translate(KH_DIGITS)
    if MULTI.search(t):
        return None
    for i, p in enumerate(EP_PATTERNS):
        m = p.search(t)
        if m:
            n = int(m.group(1))
            total = int(m.group(2)) if i == 0 else None
            if n < 1 or (total and n > total):
                continue
            return n, total
    return None


def in_order(episodes: dict) -> list[int]:
    """Episode numbers 1, 2, 3 … with no gap. Empty if Episode 1 is missing."""
    run, n = [], 1
    while str(n) in episodes:
        run.append(n)
        n += 1
    return run


def api_uploads(cid: str, pages: int) -> list[dict]:
    """Older uploads through the YouTube Data API (only if the YOUTUBE_API_KEY secret is set)."""
    import os
    import urllib.parse
    import urllib.request
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key or not cid:
        return []
    out, token = [], ""
    for _ in range(pages):
        q = {"part": "snippet", "maxResults": 50, "playlistId": "UU" + cid[2:], "key": key}
        if token:
            q["pageToken"] = token
        try:
            with urllib.request.urlopen("https://www.googleapis.com/youtube/v3/playlistItems?" + urllib.parse.urlencode(q), timeout=25) as r:
                d = json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            log.warning("YouTube API failed for %s: %s", cid, e)
            break
        for it in d.get("items") or []:
            sn = it.get("snippet") or {}
            vid = (sn.get("resourceId") or {}).get("videoId")
            if vid and sn.get("title") not in ("Private video", "Deleted video"):
                out.append({"title": sn.get("title", ""), "link": f"https://www.youtube.com/watch?v={vid}",
                            "published": sn.get("publishedAt")})
        token = d.get("nextPageToken")
        if not token:
            break
    return out


def api_playlists(cid: str, most: int = 25, pages: int = 2) -> list[dict]:
    """Every video of the channel's newest `most` playlists (YouTube Data API). TVB Cambodia keeps each series in a
    playlist (its YouTube series page), so a whole series is found even when Episode 1 is months old (Mak, 17 Dec)."""
    import os
    import urllib.parse
    import urllib.request
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key or not cid:
        return []

    def get(path: str, q: dict) -> dict:
        with urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode(dict(q, key=key)), timeout=25) as r:
            return json.loads(r.read())
    try:
        lists = get("playlists", {"part": "snippet,contentDetails", "channelId": cid, "maxResults": min(most, 50)}).get("items") or []
    except Exception as e:  # noqa: BLE001
        log.warning("YouTube playlists failed for %s: %s", cid, e)
        return []
    out = []
    for pl in lists[:most]:
        if ((pl.get("contentDetails") or {}).get("itemCount") or 0) < 3:
            continue
        token = ""
        for _ in range(pages):
            try:
                d = get("playlistItems", {"part": "snippet,contentDetails", "playlistId": pl["id"], "maxResults": 50, **({"pageToken": token} if token else {})})
            except Exception as e:  # noqa: BLE001
                log.warning("YouTube playlist %s failed: %s", pl["id"], e)
                break
            for it in d.get("items") or []:
                sn = it.get("snippet") or {}
                vid = (sn.get("resourceId") or {}).get("videoId")
                if vid and sn.get("title") not in ("Private video", "Deleted video"):
                    out.append({"title": sn.get("title", ""), "link": f"https://www.youtube.com/watch?v={vid}",
                                "published": (it.get("contentDetails") or {}).get("videoPublishedAt") or sn.get("publishedAt")})
            token = d.get("nextPageToken")
            if not token:
                break
    log.info("YouTube playlists %s: %d playlists, %d videos", cid, len(lists), len(out))
    return out


_PLAY: dict[str, bool] = {}


def playable_here(vid: str) -> bool:
    """Can this video play inside our page? Reads the public watch page: age-restricted ('LOGIN_REQUIRED'),
    removed or private videos, and videos whose owner turned off embedding, are not playable on our site."""
    import urllib.request
    if vid in _PLAY:
        return _PLAY[vid]
    if vid in API_SAID:                                  # YouTube's own API already answered (removed, age, embedding, region)
        return API_SAID[vid]
    ok = True
    try:
        req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}&hl=en",
                                     headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
        page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        m = re.search(r'"playabilityStatus":\{"status":"(\w+)"', page)
        status = m.group(1) if m else "none"
        age = "confirm your age" in page or '"ytAgeRestricted"' in page or '"isFamilySafe":false' in page
        bot_wall = "not a bot" in page  # YouTube asks cloud servers to sign in: no real answer, keep the video
        premiere = status == "LIVE_STREAM_OFFLINE" or '"isUpcoming":true' in page   # scheduled Premiere (Tiger Cubs EP2, 9 Dec)
        if age or premiere or '"playableInEmbed":false' in page or status in ("ERROR", "UNPLAYABLE") \
                or (status == "LOGIN_REQUIRED" and not bot_wall):
            ok = False
        log.info("Playable %s: status=%s age=%s bot_wall=%s ok=%s", vid, status, age, bot_wall, ok)
    except Exception as e:  # noqa: BLE001  (cannot check: keep it, the editor can hide it)
        log.warning("Playability check failed for %s: %s", vid, e)
    _PLAY[vid] = ok
    return ok


REL: dict[str, str] = {}       # video id -> when it is/was out (UTC ISO): Premiere start, else upload time (17 Dec)
API_SAID: dict[str, bool] = {}  # 23 Dec: hundreds of page checks a night ended in "429 Too Many Requests" and told us nothing
GONE: set[str] = set()         # stored videos YouTube no longer has (deleted or private)
WHY: dict[str, str] = {}       # video id -> why it was refused (23 Dec: Tiger Cubs stopped at Ep 11 and no log said why)
TONIGHT: set[str] = set()      # Premieres that start by tonight's opening (19:00): shown tonight (Mak, 17 Dec)


def tonight_opens(cfg: dict, now: datetime | None = None) -> str:
    """Tonight's opening time (config watch.opens, Cambodia time) as UTC ISO, for comparing with Premiere times."""
    now = now or datetime.now(KH)
    hh, mm = (int(x) for x in str((cfg.get("watch") or {}).get("opens", "19:00")).split(":"))
    return now.astimezone(KH).replace(hour=hh, minute=mm, second=0, microsecond=0).astimezone(timezone.utc).isoformat()


def refused(v: dict, region: str, tonight: bool = False) -> str:
    """Why a video (YouTube API item) cannot be shown here, in words; '' = it can."""
    cd, st = v.get("contentDetails") or {}, v.get("status") or {}
    rr = cd.get("regionRestriction") or {}
    if (rr.get("allowed") is not None and region not in rr["allowed"]) or region in (rr.get("blocked") or []):
        return f"blocked in {region} by its owner"
    if st.get("embeddable") is False:
        return "owner does not allow it on other websites"
    if (cd.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted":
        return "age-restricted by YouTube"
    if (v.get("snippet") or {}).get("liveBroadcastContent") in ("upcoming", "live") and not tonight:
        return "Premiere after tonight's opening"
    return ""


def _api(path: str, q: dict) -> dict:
    import os
    import urllib.parse
    import urllib.request
    q = dict(q, key=os.environ.get("YOUTUBE_API_KEY", ""))
    with urllib.request.urlopen(f"https://www.googleapis.com/youtube/v3/{path}?" + urllib.parse.urlencode(q), timeout=25) as r:
        return json.loads(r.read())


def seconds(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def why(cfg: dict) -> str:
    """Every episode of the pinned series, as YouTube describes it now: shown or refused, and why. Changes nothing."""
    state = json.loads(STATE.read_text(encoding="utf-8"))
    out = []
    for pin in (cfg.get("watch") or {}).get("pin") or []:
        for key, s in state.items():
            if s["channel"] != pin.get("channel") or not re.search(pin["words"], key + s.get("title", ""), re.I):
                continue
            eps = sorted((int(n), e["id"]) for n, e in s["episodes"].items())
            got = {v["id"]: v for v in _api("videos", {"part": "snippet,status,contentDetails,liveStreamingDetails", "id": ",".join(i for _, i in eps)}).get("items") or []}
            for n, i in eps:
                v = got.get(i)
                lsd = (v or {}).get("liveStreamingDetails") or {}
                out.append(f"Ep {n} {i}: " + (f"{refused(v, 'KH') or 'OK'} | {v['snippet'].get('liveBroadcastContent')} | scheduled {lsd.get('scheduledStartTime')} "
                           f"| started {lsd.get('actualStartTime')} | published {v['snippet'].get('publishedAt')} | {v['status'].get('privacyStatus')} "
                           f"| embeddable {v['status'].get('embeddable')} | region {v['contentDetails'].get('regionRestriction')}" if v else "NOT RETURNED (private or deleted)"))
            ch = next((c for c in cfg["watch"]["channels"] if c["name"] == pin.get("channel")), {})
            cid = youtube_channel_id(ch)
            known = {i for _, i in eps}
            for it in api_uploads(cid, 3) + api_playlists(cid, 25):
                if re.search(pin["words"], it["title"], re.I) and video_id(it["link"]) not in known:
                    known.add(video_id(it["link"]))
                    out.append(f"  other upload: {it['published']} {it['link']} {it['title'][:120]}")
    return "\n".join(out)


def probe(handles: list[str], region: str = "KH", least: int = 60 * 60, pages: int = 6) -> str:
    """Which full films (an hour or longer) of a channel can play on our site in `region`. Prints; changes nothing."""
    out = []
    for h in handles:
        try:
            by = {"forHandle": h} if h.startswith("@") else {"id": h}
            if re.fullmatch(r"[\w-]{11}", h):              # a video: test the channel that posted it
                it = _api("videos", {"part": "snippet", "id": h}).get("items") or []
                by = {"id": it[0]["snippet"]["channelId"] if it else ""}
            ch = (_api("channels", {"part": "snippet,statistics,contentDetails", **by}).get("items") or [None])[0]
            if not ch:
                out.append(f"## {h}: not found")
                continue
            ids, tok = [], ""
            for _ in range(pages):
                d = _api("playlistItems", {"part": "contentDetails", "maxResults": 50, "playlistId": ch["contentDetails"]["relatedPlaylists"]["uploads"], **({"pageToken": tok} if tok else {})})
                ids += [x["contentDetails"]["videoId"] for x in d.get("items") or []]
                tok = d.get("nextPageToken") or ""
                if not tok:
                    break
            vids = []
            for n in range(0, len(ids), 50):
                vids += _api("videos", {"part": "snippet,status,contentDetails,statistics", "id": ",".join(ids[n:n + 50])}).get("items") or []
        except Exception as e:  # noqa: BLE001
            out.append(f"## {h}: failed ({e})")
            continue
        long = [v for v in vids if least <= seconds(v["contentDetails"].get("duration", "")) <= 4 * 3600]
        good = [v for v in long if not refused(v, region)]
        reasons: dict[str, int] = {}
        for v in long:
            if r := refused(v, region):
                reasons[r] = reasons.get(r, 0) + 1
        sn = ch["snippet"]
        out.append(f"## {h} = {sn['title']} | {ch['id']} | country {sn.get('country')} | {ch['statistics'].get('subscriberCount')} subscribers | "
                   f"{len(vids)} videos read, {len(long)} films, {len(good)} play in {region} | refused {reasons}\n   about: {' '.join(sn.get('description', '').split())[:260]}")
        good.sort(key=lambda v: -int(v["statistics"].get("viewCount", 0)))
        out += [f"   - {v['snippet']['publishedAt'][:10]} {seconds(v['contentDetails']['duration']) // 60}min {int(v['statistics'].get('viewCount', 0)):,} views | {v['snippet']['title'][:110]} | {v['id']}" for v in good[:8]]
    return "\n".join(out)


def blocked_in(region: str, ids: list[str], until: str | None = None) -> set[str]:
    """Videos that cannot play in `region` (YouTube Data API; only with the YOUTUBE_API_KEY secret).
    17 Dec (Mak: "if it is coming tonight, build up-to-date series"): a scheduled or running Premiere that starts no later
    than `until` (tonight's opening) is NOT blocked — it is tonight's new episode (TONIGHT). Later Premieres still are."""
    import os
    import urllib.parse
    import urllib.request
    key = os.environ.get("YOUTUBE_API_KEY")
    out: set[str] = set()
    if not key or not region:
        return out
    ids = [i for i in dict.fromkeys(ids) if i]
    for n in range(0, len(ids), 50):
        q = {"part": "contentDetails,status,snippet,liveStreamingDetails", "id": ",".join(ids[n:n + 50]), "key": key}
        try:
            with urllib.request.urlopen("https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(q), timeout=25) as r:
                d = json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            log.warning("YouTube API region check failed: %s", e)
            return out
        gone = set(ids[n:n + 50]) - {v["id"] for v in d.get("items") or []}
        GONE.update(gone)
        out |= gone                                     # deleted or private: never offered to readers
        WHY.update({g: "removed or made private on YouTube" for g in gone})
        for v in d.get("items") or []:
            sn, lsd = v.get("snippet") or {}, v.get("liveStreamingDetails") or {}
            start = lsd.get("actualStartTime") or lsd.get("scheduledStartTime") or sn.get("publishedAt")
            if start:
                REL[v["id"]] = start
            if sn.get("liveBroadcastContent") in ("upcoming", "live") and until and start and _utc(start) <= _utc(until):
                TONIGHT.add(v["id"])
            why = refused(v, region, v["id"] in TONIGHT)
            API_SAID[v["id"]] = not why
            if why:
                out.add(v["id"])
                WHY[v["id"]] = f"{why} (starts/out {start})"
    return out


def _utc(iso: str) -> datetime:
    return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(timezone.utc)


def _kh_day(iso: str | None) -> str:
    try:
        return _utc(iso).astimezone(KH).date().isoformat()
    except (TypeError, ValueError):
        return ""


def rest_until(nights: list[str], rotate_days: int, rest_days: int) -> str:
    """Rotation (Mak, 17 Dec: «ស្រមោលក្បត់» stayed 5 nights): a series shown `rotate_days` nights in a row rests for
    `rest_days` days after its last night, so another series gets the place. '' = not resting."""
    days = sorted({d for d in nights or [] if d})
    if not days or rotate_days <= 0:
        return ""
    run = 1
    for a, b in zip(reversed(days[:-1]), reversed(days[1:])):
        if (datetime.fromisoformat(b) - datetime.fromisoformat(a)).days == 1:
            run += 1
        else:
            break
    return (datetime.fromisoformat(days[-1]) + timedelta(days=rest_days)).date().isoformat() if run >= rotate_days else ""


def track_series(cfg: dict, items: list[dict]) -> dict:
    """Add every episode seen tonight to data/watch_series.json; drop series not updated for `forget_days`."""
    wc = cfg.get("watch") or {}
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        state = {}
    now = datetime.now(timezone.utc)
    for it in items:
        ep = episode_no(it["title"])
        vid = video_id(it["link"])
        if not ep or not vid or "/shorts/" in it["link"] or hits(wc.get("skip_words") or [], it["title"]):
            continue
        key = f"{it['channel']}|{series(it['title'])}"
        s = state.setdefault(key, {"channel": it["channel"], "country": it.get("country", ""), "khmer_made": it.get("khmer_made", False),
                                   "title": "", "total": None, "episodes": {}})
        s["episodes"].setdefault(str(ep[0]), {"id": vid, "title": it["title"], "published": it.get("published")})
        if ep[1]:
            s["total"] = ep[1]
        if ep[0] == 1 or not s["title"]:
            s["title"] = show_name(it["title"])
        s["seen"] = now.isoformat(timespec="minutes")
        if it.get("published") and it["published"] > (s.get("latest") or ""):
            s["latest"] = it["published"]
    forget = now - timedelta(days=wc.get("forget_days", 90))
    state = {k: v for k, v in state.items() if datetime.fromisoformat(v.get("seen", now.isoformat())) >= forget}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return state


def replace_gone(state: dict, items: list[dict], gone: set[str]) -> list[str]:
    """23 Dec (Tiger Cubs stuck at Ep 11 for 2 days): the first video found for an episode was kept for ever, so when the
    channel removed Ep 12 and put it up again, the new upload was ignored. A removed video is now replaced by the channel's
    current upload of the SAME series and episode. Returns what changed, for the log."""
    done = []
    for it in items:
        ep, vid = episode_no(it["title"]), video_id(it["link"])
        if not ep or not vid or vid in gone or "/shorts/" in it["link"]:
            continue
        s = state.get(f"{it['channel']}|{series(it['title'])}")
        e = (s or {}).get("episodes", {}).get(str(ep[0]))
        if e and e["id"] in gone:
            done.append(f"{s['title']} Ep {ep[0]}: {e['id']} → {vid}")
            s["episodes"][str(ep[0])] = {"id": vid, "title": it["title"], "published": it.get("published")}
    if done:
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return done


def series_picks(cfg: dict, state: dict, bad: set | None = None, today: str | None = None) -> list[dict]:
    """RULE (Mak, 3 Dec 2026): a series is shown only with its episodes IN ORDER from Episode 1, and only when at
    least `min_episodes` are available with no gap. Otherwise it is not played."""
    wc = cfg.get("watch") or {}
    # 17 Dec: the slot count was called `n` and the episode loops below reused `n`, so after the last series checked
    # (often a 1-episode clip) only ONE regular series was picked instead of 3. Now `slots`.
    need, slots = wc.get("min_episodes", 3), (wc.get("sections") or {}).get("series", 3)
    hidden = {video_id(h) or h for h in wc.get("hide") or []}
    active = {ch["name"] for ch in wc.get("channels") or [] if ch.get("enabled", True) is not False}
    today = today or datetime.now(KH).date().isoformat()
    # 23 Dec (Mak: "unpin after tonight"): `until` = the last night a pin counts; then it is a regular series again
    pins = [p for p in wc.get("pin") or [] if str(p.get("until") or "9999") >= today]   # Mak, 15 Dec: pinned series get ONE MORE slot (e.g. TVB Tiger Cubs)
    audio = {ch["name"]: ch.get("audio", "") for ch in wc.get("channels") or []}
    rot, rest = int(wc.get("rotate_days", 4)), int(wc.get("rest_days", 7))

    def pin_of(key: str, s: dict) -> dict | None:
        text = f"{key} {s.get('title', '')} " + " ".join(e.get("title", "") for e in s["episodes"].values())
        for p in pins:
            if p.get("channel", s["channel"]) == s["channel"] and re.search(p["words"], text, re.I):
                return p
        return None

    ok = []
    for key, s in state.items():
        if s["channel"] not in active:              # channel switched off (e.g. blocked in Cambodia)
            continue
        pin = pin_of(key, s)
        need_s = int(pin.get("min_episodes", 1)) if pin else need   # a pinned series shows from Episode 1, still in order
        run = in_order(s["episodes"])
        for i, n in enumerate(run):                      # blocked / not out yet (Premiere) per YouTube API: stop there
            if s["episodes"][str(n)]["id"] in (bad or set()):
                run = run[:i]
                break
        if wc.get("check_playable", True) and run and len(run) >= need_s:
            for i, n in enumerate(run):                  # in order from Episode 1: stop at the first that cannot play
                vid = s["episodes"][str(n)]["id"]
                if vid not in TONIGHT and not playable_here(vid):   # tonight's Premiere: out by 19:00 (17 Dec)
                    run = run[:i]
                    break
        if len(run) < need_s or "1" not in s["episodes"] or s["episodes"]["1"]["id"] in hidden:
            continue
        eps = [{"n": i, "id": s["episodes"][str(i)]["id"], "title": s["episodes"][str(i)]["title"]} for i in run]
        rel = {e["n"]: REL.get(e["id"]) or s["episodes"][str(e["n"])].get("published") for e in eps}
        # the big pick opens at TONIGHT's new episode (Mak, 17 Dec: "today shall be 05/13"); readers can go back
        start = next((n for n in run if _kh_day(rel[n]) == today), 1)
        newest = max((r for r in rel.values() if r), default=None, key=lambda r: _utc(r))
        resting = "" if pin else rest_until(s.get("nights") or [], rot, rest)
        ok.append({"kind": "series", "id": eps[0]["id"], "title": s["title"] or eps[0]["title"], "channel": s["channel"],
                   "country": s.get("country", ""), "khmer_made": s.get("khmer_made", False), "total": s.get("total"),
                   "complete": bool(s.get("total") and len(run) >= s["total"]), "episodes": eps, "start": start,
                   "link": f"https://www.youtube.com/watch?v={eps[start - 1]['id']}", "published": newest or s.get("latest"),
                   "pinned": bool(pin), "key": key, "resting": bool(resting and resting > today)})
    first = {ch["name"] for ch in wc.get("channels") or [] if ch.get("first")}
    # resting series last (rotation, 17 Dec); then Khmer-made, KOOL first (9 Dec), Khmer audio (17 Dec), newest
    nights = {k: len(v.get("nights") or []) for k, v in state.items()}     # fewer nights shown first: every series gets a turn
    yday = (datetime.fromisoformat(today) - timedelta(days=1)).date().isoformat()
    # shown last night (or already picked today by an earlier run: reruns and backups keep the same picks) keeps its place
    going = {k for k, v in state.items() if {yday, today} & set(v.get("nights") or [])}
    ok.sort(key=lambda c: (c["resting"], c["key"] not in going, not c["khmer_made"], c["channel"] not in first, audio.get(c["channel"]) != "km",
                           nights.get(c["key"], 0), _age(c)))
    pinned = [c for c in ok if c.get("pinned")]          # pinned series first, ON TOP of the usual `n`
    ok = [c for c in ok if not c.get("pinned")]
    picked, seen = [], set()
    for c in ok:                                         # one series per channel first
        if len(picked) < slots and c["channel"] not in seen:
            picked.append(c)
            seen.add(c["channel"])
    for c in ok:
        if len(picked) < slots and c not in picked:
            picked.append(c)
    return pinned + picked


KINDS = {"series": "📺 Series", "film": "🎬 Movie night", "trailer": "🍿 Now in cinemas (trailers)"}
FIELDS = ("id", "title", "link", "channel", "country", "kind", "khmer_made", "published", "total", "complete", "episodes", "start", "audio", "host", "minutes", "age", "genre")


def remember_nights(state: dict, picks: list[dict], today: str) -> None:
    """Note tonight for every series picked (rotation, 17 Dec). Several runs a day count as one night."""
    for p in picks:
        s = state.get(p.get("key") or "")
        if s is not None and today not in (s.get("nights") or []):
            s["nights"] = sorted(set(s.get("nights") or []) | {today})[-30:]
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def candidates(cfg: dict) -> list[dict]:
    wc = cfg.get("watch") or {}
    out = []
    for ch in wc.get("channels") or []:
        if ch.get("enabled", True) is False:
            continue
        kind = ch.get("kind", "series")
        age = ch.get("max_age_hours") or (wc.get("max_age_hours", 336) if kind != "film" else 24 * 365 * 10)
        need = re.compile(ch["require"], re.I) if ch.get("require") else None
        items = fetch_youtube(ch, age)
        if (kind == "series" and ch.get("api_pages", wc.get("api_pages", 4))) or (kind == "film" and ch.get("api_pages")):
            seen_links = {i["link"] for i in items}
            items += [i for i in api_uploads(youtube_channel_id(ch), ch.get("api_pages", wc.get("api_pages", 4)))
                      if i["link"] not in seen_links]
        if kind == "series" and ch.get("playlists"):    # the channel's series pages (TVB, 17 Dec)
            seen_links = {i["link"] for i in items}
            items += [i for i in api_playlists(youtube_channel_id(ch), int(ch.get("playlists_max", 25)))
                      if i["link"] not in seen_links]
        for it in items:
            if need and not need.search(it["title"]):
                continue
            out.append({"id": video_id(it["link"]), "title": it["title"], "link": it["link"], "channel": ch["name"],
                        "country": ch.get("country", ""), "kind": kind, "khmer_made": bool(ch.get("khmer_made")),
                        "episode": kind != "series" or bool(EPISODE.search(it["title"])), "published": it.get("published"),
                        "rank": ch.get("rank", 5)})
    return out


def minutes(rt) -> float:
    """Archive runtime ("1:13:05", "73 min", "01:13:05") in minutes; unknown -> 999 (kept: many copies have none)."""
    rt = str(rt[0] if isinstance(rt, list) and rt else rt or "").strip()
    if not rt:
        return 999
    if re.fullmatch(r"\d+:\d{1,2}(:\d{1,2}(\.\d+)?)?", rt):
        parts = [float(x) for x in rt.split(":")]
        return parts[0] * 60 + parts[1] + (parts[2] / 60 if len(parts) > 2 else 0) if len(parts) == 3 else parts[0] + parts[1] / 60
    m = re.search(r"(\d+)\s*min", rt)
    return float(m.group(1)) if m else 999


def archive_playable(ident: str, fetch=None) -> bool:
    """The Archive's own player can play this copy (Mak, 9 Dec 21:51: "Hollywood classic could not be played"):
    the item is open (not dark / restricted / removed) and has a browser video file (MP4 / h.264 / WebM) of real length."""
    import urllib.request
    if fetch is None:
        def fetch(u):
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "khmerasian-watch"}), timeout=25) as r:
                return json.loads(r.read())
    try:
        m = fetch(f"https://archive.org/metadata/{ident}")
    except Exception as e:  # noqa: BLE001
        log.warning("Archive: cannot check %s: %s", ident, e)
        return False
    md = m.get("metadata") or {}
    if not m or m.get("is_dark") or m.get("is_restricted") or str(md.get("access-restricted-item", "")).lower() == "true":
        return False
    for f in m.get("files") or []:
        name, fmt = str(f.get("name", "")), str(f.get("format", ""))
        if re.search(r"\.(mp4|webm|ogv)$", name, re.I) and re.search(r"mpeg4|h\.264|webm|ogg video", fmt, re.I):
            try:
                if float(f.get("length") or 0) >= 40 * 60 or (not f.get("length") and int(f.get("size") or 0) > 100_000_000):
                    return True
            except ValueError:
                continue
    return False


def archive_classics(cfg: dict, shown: list[str], playable=archive_playable, keep: set | None = None) -> list[dict]:
    """Hollywood classics (Mak, 9 Dec): public-domain films from the Internet Archive's Feature Films collection,
    found by title + year (the most-watched copy). Played in the Archive's own player; each film shown once."""
    import urllib.parse
    import urllib.request
    wc = cfg.get("watch") or {}
    out = []
    for c in wc.get("classics") or []:
        if f'classic:{c["title"]} ({c["year"]})' in shown and f'{c["title"]} ({c["year"]})' not in (keep or set()):   # once per FILM (17 Dec)
            continue
        q = (f'title:("{c["title"]}") AND year:{c["year"]} AND mediatype:movies '
             f'AND collection:(feature_films OR moviesandfilms OR silent_films OR film_noir) AND NOT title:(trailer)')
        url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
            [("q", q), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "downloads"), ("fl[]", "runtime"), ("sort[]", "downloads desc"),
             ("rows", "10"), ("output", "json")])
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "khmerasian-watch"}), timeout=25) as r:
                docs = json.loads(r.read()).get("response", {}).get("docs") or []
        except Exception as e:  # noqa: BLE001
            log.warning("Archive search failed for %s: %s", c["title"], e)
            continue
        norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())  # noqa: E731
        docs = [d for d in docs if norm(c["title"]) in norm(str(d.get("title", "")))
                and not re.search(r"short|clip|trailer|excerpt|scene|preview|sample", f'{d["identifier"]} {d.get("title", "")}', re.I)
                and minutes(d.get("runtime")) >= 40]          # the full film only (9 Dec: a "comedy-short" copy was picked)
        if not docs:
            log.info("Archive: no copy of %s (%s)", c["title"], c["year"])
            continue
        ident = next((d["identifier"] for d in docs if d["identifier"] not in shown and playable(d["identifier"])), None)
        if not ident:                                   # no copy the player can play: skip the film, never show a dead player
            log.info("Archive: no playable copy of %s (%s)", c["title"], c["year"])
            continue
        out.append({"id": ident, "title": f'{c["title"]} ({c["year"]})', "link": f"https://archive.org/details/{ident}",
                    "channel": "Internet Archive · Hollywood classic", "country": "us", "kind": "film", "khmer_made": False,
                    "episode": True, "published": None, "rank": wc.get("classics_rank", 1), "host": "archive", "audio": "en"})
    return out


def run(cfg: dict, send: bool = True) -> dict:
    wc = cfg.get("watch") or {}
    today = datetime.now(KH).date().isoformat()
    old = {}
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        pass
    shown = list(old.get("shown") or [])
    cands = candidates(cfg)
    hide = list(wc.get("hide") or [])
    until = tonight_opens(cfg)
    bad = blocked_in(wc.get("region", "KH"), [c["id"] for c in cands], until)
    if bad:
        log.info("Watch tonight: %d videos blocked in %s or not embeddable, skipped", len(bad), wc.get("region", "KH"))
        cands = [c for c in cands if c["id"] not in bad]
    skip = wc.get("skip_words") or []
    picks = []
    state = track_series(cfg, [c for c in cands if c["kind"] == "series"])
    for kind, n in (wc.get("sections") or {"series": 3, "film": 1, "trailer": 3}).items():
        if kind == "series":
            ep_ids = [e["id"] for st in state.values() for e in st["episodes"].values()]
            bad_eps = blocked_in(wc.get("region", "KH"), ep_ids, until)
            for line in replace_gone(state, cands, GONE):
                log.info("Watch tonight: re-uploaded %s", line)
            sp = series_picks(cfg, state, bad_eps, today)
            for p in sp:                                 # why a series stops before the episodes that exist (23 Dec)
                eps, n = (state.get(p["key"]) or {}).get("episodes", {}), len(p["episodes"]) + 1
                if str(n) in eps:
                    p["stopped"] = f"Ep {n}: {WHY.get(eps[str(n)]['id'], 'does not play on our site')}"
                    log.info("Watch tonight: %s stops at Ep %d — %s", p["title"], n - 1, p["stopped"])
            remember_nights(state, sp, today)
            picks += sp
            continue
        if kind == "film" and (wc.get("cinema") or {}).get("channels"):     # 23 Dec: a modern film, random, new every night
            from . import cinema
            try:
                f = cinema.run(cfg, picks, old, today)
            except Exception as e:  # noqa: BLE001
                log.warning("Cinema failed: %s", e)
                f = None
            if f:
                picks.append(dict(f, episode=True))
                continue
        pool = [c for c in cands if c["kind"] == kind]
        if wc.get("check_playable", True):
            pool = [c for c in pool if c["id"] not in hide and playable_here(c["id"])] if len(pool) <= 60 else pool
        if kind == "film":                     # Hollywood classics from the Internet Archive (not YouTube: no YouTube checks)
            tonight = {p["title"] for p in old.get("picks") or [] if old.get("date") == today and p.get("host") == "archive"}
            pool += [c for c in archive_classics(cfg, shown, keep=tonight) if c["id"] not in hide]   # a rerun keeps tonight's film
        if kind == "film":                     # a film is shown once, then never again
            pool = [c for c in pool if c["id"] not in shown or c["id"] in {p["id"] for p in old.get("picks") or []
                                                                           if old.get("date") == today}]
        picks += choose(pool, n, [w for w in skip if not (kind == "trailer" and w in ("trailer", "teaser"))], hide)
    if old.get("date") == today:
        previous = old.get("previous")
    else:
        previous = {k: old.get(k) for k in ("date", "picks")} if old.get("picks") else None
    audio = {ch["name"]: ch.get("audio", "") for ch in wc.get("channels") or []}
    for p in picks:                                  # the language people hear: not Khmer -> Khmer subtitles on (9 Dec)
        p["audio"] = p.get("audio") or audio.get(p["channel"], "")
    shown = (shown + [p["id"] for p in picks if p["kind"] == "film" and p["id"] not in shown])
    # 17 Dec: a classic is remembered by its FILM name too ("classic:His Girl Friday (1940)"): before, the next Archive copy
    # of the same film came back the next night (Gulliver's Travels, The Little Princess, His Girl Friday 15–17 Dec)
    shown = (shown + [f"classic:{p['title']}" for p in picks if p.get("host") == "archive" and f"classic:{p['title']}" not in shown])[-500:]
    data = {"date": today, "opens": wc.get("opens", "19:00"), "updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
            "picks": [{k: p.get(k) for k in FIELDS} for p in picks], "previous": previous, "shown": shown}
    if picks or not old.get("picks"):
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log.info("Watch tonight: %d candidates, %d picks", len(cands), len(picks))
    if send and picks:
        from .telegram import send_message
        lines = ["🌙 WATCH TONIGHT (on the site from 19:00)"]
        for kind, label in KINDS.items():
            ps = [p for p in picks if p["kind"] == kind]
            if ps:
                lines += ["", label] + [f"• {p['title']}" + (f" (Ep 1–{len(p['episodes'])}{' of ' + str(p['total']) if p.get('total') else ''})" if p.get("episodes") else "")
                                        + (f"\n  ⚠️ {p['stopped']}" if p.get("stopped") and p.get("pinned") else "")
                                        + f"\n  {p['channel']}{' · Khmer-made' if p['khmer_made'] else ''} · {p['link']}" for p in ps]
        lines += ["", "To hide a video: add its link to `watch: hide:` in config.yaml."]
        send_message("\n".join(lines))
    return data


def check(cfg: dict) -> str:
    wc = cfg.get("watch") or {}
    rows = ["", "## Watch tonight channels", "", "| Channel | Kind | Usable videos | Feed |", "|---|---|---|---|"]
    for ch in wc.get("channels") or []:
        if ch.get("enabled", True) is False:
            rows.append(f"| {ch['name']} | {ch.get('kind', 'series')} | off | |")
            continue
        cid = youtube_channel_id(ch)
        n = len(candidates({"watch": dict(wc, channels=[dict(ch, channel_id=cid)])})) if cid else 0
        rows.append(f"| {ch['name']} | {ch.get('kind', 'series')} | {n if cid else 'channel not found'} | {youtube_diag(cid) if cid else ''} |")
    return "\n".join(rows) + "\n"
