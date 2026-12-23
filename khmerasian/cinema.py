"""Cinema programme (Mak, 23 Dec 2026): modern full films from the makers' own channels, one new film a night for Watch
tonight, and a cinema-style programme of three halls for the private page taprom.com/cinema/ (docs/cinema.json).

Films come from config `watch.cinema`: `featured` first (in random order), then a random film of the channels, each film
shown once. Only films YouTube says can play in Cambodia on other websites. Nothing is downloaded or re-hosted. No AI.
"""
from __future__ import annotations

import json
import random
import re
from datetime import datetime, timedelta, timezone

from . import watch as W
from .common import ROOT, log
from .text import hits

OUT = ROOT / "docs" / "cinema.json"
KH = W.KH
LATIN = re.compile(r"[A-Za-z][A-Za-z0-9 '’:,.!&\-]{2,}")
KHMER = re.compile(r"[\u1780-\u17ff][\u1780-\u17ff\u200b\s]*")
HORROR = re.compile(r"horror|ghost|zombie|demon|haunt|ខ្មោច|រន្ធត់|恐怖|惊悚|鬼|僵尸|丧尸", re.I)
GENRES = [("horror", HORROR), ("comedy", re.compile(r"comedy|喜剧|搞笑|កំប្លែង", re.I)), ("adventure", re.compile(r"adventure|冒险|玄幻|奇幻|寻龙|tomb|fantasy", re.I)),
          ("action", re.compile(r"action|动作|特工|agent|sniper|kung ?fu|武侠|功夫|警", re.I)), ("romance", re.compile(r"romance|love|爱情|ស្នេហ៍|ស្នេហា", re.I))]


def film_name(title: str) -> str:
    """A clean name: 'Operation: Wolf Snake' out of '4K MULTISUB【狼蛇行动 Operation: Wolf Snake】…'; Khmer kept.
    '' when there is no name a Khmer or English reader could read (such films are not shown)."""
    tags = re.compile(r"^\W*(\d*k?\s*)?(multi ?sub|eng ?sub|sub|4k|full( movie)?)\W*$", re.I)
    names = re.findall(r"[【《]([^】》]*)[】》]", title) + re.findall(r"》\s*/?\s*([A-Za-z][A-Za-z0-9 '’:,.!&\-]+)", title)
    got = [g.strip(" -:/.") for n in names for g in LATIN.findall(n) if not tags.match(g)]
    if got:
        return max(got, key=len)
    if re.search(r"[\u4e00-\u9fff]", title):
        return ""
    t = re.sub(r"\[[^\]]*\]|\([^)]*free[^)]*\)|full (horror )?movie|feature film|life film|sastra film|\b20\d\d\b|[«»\"“”#🔥😱💔😅]", " ", title, flags=re.I)
    t = re.sub(r"ភាពយន្តជីវិត|ភាពយន្តខា?្ន?តធំ|៖\s*រឿង|\(\s*\)|\u200b", " ", t)
    t = re.sub(r"^\s*\d{1,3}\.\s*", "", t)                                 # Sastra's film numbers: "165. Step Daughter"
    parts = [re.sub(r"\s+", " ", p).strip(" -–:/.") for p in re.split(r"[|｜]", t)]
    parts = [p for p in parts if len(p) > 1]
    en = next((p for p in parts if not KHMER.search(p)), "")
    km = next((p for p in parts if KHMER.search(p)), "")
    return " · ".join(p for p in (en, km) if p)[:90]


def genre(title: str) -> str:
    return next((g for g, rx in GENRES if rx.search(title)), "")


def film(v: dict, ch: dict, over: dict | None = None) -> dict:
    title, over = v["snippet"]["title"], over or {}
    g = over.get("genre") or genre(title)
    km = ch.get("audio") == "km"
    return {"id": v["id"], "title": over.get("title") or film_name(title), "link": f"https://www.youtube.com/watch?v={v['id']}", "channel": ch["name"],
            "country": ch.get("country", ""), "kind": "film", "khmer_made": bool(ch.get("khmer_made")), "audio": ch.get("audio", ""),
            "minutes": round(W.seconds(v["contentDetails"].get("duration", "")) / 60), "published": v["snippet"].get("publishedAt"),
            "genre": g, "age": over.get("age") or (16 if g == "horror" else 13), "views": int((v.get("statistics") or {}).get("viewCount", 0))}


def fits(v: dict, ch: dict, cfg: dict, now: datetime) -> bool:
    cc = (cfg.get("watch") or {}).get("cinema") or {}
    title = v["snippet"].get("title", "")
    mins = W.seconds(v["contentDetails"].get("duration", "")) / 60
    if not ch.get("min_minutes", 60) <= mins <= cc.get("max_minutes", 170) or W.refused(v, cfg["watch"].get("region", "KH")):
        return False
    if v["snippet"].get("liveBroadcastContent") in ("upcoming", "live") or any(w.lower() in title.lower() for w in cc.get("skip") or []):
        return False
    if hits([w for w in cfg["watch"].get("skip_words") or []], title) or (ch.get("require") and not re.search(ch["require"], title, re.I)):
        return False
    if (now - W._utc(v["snippet"]["publishedAt"])).days < cc.get("min_days", 7):      # members-only "early access" opens to all later
        return False
    return int((v.get("statistics") or {}).get("viewCount", 0)) >= ch.get("min_views", 5000) and bool(film_name(title))


def details(ids: list[str], api=None) -> list[dict]:
    api, out = api or W._api, []
    for n in range(0, len(ids), 50):
        out += api("videos", {"part": "snippet,status,contentDetails,statistics", "id": ",".join(ids[n:n + 50])}).get("items") or []
    return out


def pool(cfg: dict, api=None, now: datetime | None = None) -> tuple[list[dict], list[dict]]:
    """(featured, films of the channels) that can play in Cambodia today."""
    api, now = api or W._api, now or datetime.now(timezone.utc)
    cc = (cfg.get("watch") or {}).get("cinema") or {}
    chans = {c["name"]: c for c in cc.get("channels") or []}
    want = {f["id"]: f for f in cc.get("featured") or []}
    try:
        featured = [film(v, chans[want[v["id"]]["channel"]], want[v["id"]]) for v in details(list(want), api) if not W.refused(v, cfg["watch"].get("region", "KH"))]
    except Exception as e:  # noqa: BLE001
        log.warning("Cinema: featured films failed: %s", e)
        featured = []
    films = []
    for ch in chans.values():
        try:
            ids, tok = [], ""
            for _ in range(int(ch.get("pages", 6))):
                d = api("playlistItems", {"part": "contentDetails", "maxResults": 50, "playlistId": "UU" + ch["channel_id"][2:], **({"pageToken": tok} if tok else {})})
                ids += [x["contentDetails"]["videoId"] for x in d.get("items") or []]
                tok = d.get("nextPageToken") or ""
                if not tok:
                    break
            got = [film(v, ch) for v in details([i for i in ids if i not in want], api) if fits(v, ch, cfg, now)]
        except Exception as e:  # noqa: BLE001
            log.warning("Cinema: %s failed: %s", ch["name"], e)
            continue
        names: set[str] = {f["title"].lower() for f in featured + films}
        fresh = []
        for f in sorted(got, key=lambda f: -f["views"]):                  # the same film put up twice counts once
            if f["title"].lower() not in names:
                names.add(f["title"].lower())
                fresh.append(f)
        got = fresh
        log.info("Cinema: %s — %d films of %d videos", ch["name"], len(got), len(ids))
        films += got
    return featured, films


def draw(cands: list[dict], used: set[str], rnd: random.Random) -> dict | None:
    """A random film: first a random channel, then one of its films, so the biggest channel does not win every night."""
    left = [f for f in cands if f["id"] not in used]
    if not left:
        return None
    ch = rnd.choice(sorted({f["channel"] for f in left}))
    return rnd.choice(sorted((f for f in left if f["channel"] == ch), key=lambda f: f["id"]))


def add_time(start: str, minutes: int, gap: int = 10) -> str:
    h, m = map(int, start.split(":"))
    t = h * 60 + m + minutes + gap
    t = -(-t // 5) * 5                                       # up to the next 5 minutes, like a cinema board
    return f"{t // 60 % 24:02d}:{t % 60:02d}"


def tonight_ep(p: dict, nights: list[str], today: str) -> int:
    """Which episode a cinema shows tonight: the NEW one if it came out today; a finished pinned series its last one;
    otherwise one further each night the series has been on (night 1 = Ep 1)."""
    n = len(p["episodes"])
    if (p.get("start") or 1) > 1:
        return p["start"]
    if p.get("pinned"):
        return n
    return min(max(1, len([d for d in nights or [] if d <= today])), n)


def series_show(p: dict, lengths: dict[str, int], today: bool) -> dict:
    n = p.get("cine_ep") or p.get("start") or 1
    if not today:
        n += 1
    ep = next((e for e in p["episodes"] if e["n"] == n), None)
    pic = ep or p["episodes"][-1]                                           # not out yet: "next episode", the last one's picture
    return {**{k: p.get(k) for k in ("channel", "country", "khmer_made", "audio")}, "title": re.sub(r"\s*▶\s*", " ", p["title"]).strip(), "kind": "series", "id": pic["id"], "series": p["id"],
            "ep": n if ep else None, "eps": len(p["episodes"]), "total": p.get("total"), "minutes": lengths.get(pic["id"], 45), "age": 13, "genre": "series"}


def build_day(day: str, series: list[dict], featured: list[dict], films: list[dict], used: set[str], lengths: dict[str, int], opens: str, first: dict | None = None,
              today: bool = True) -> dict:
    """Three halls: 1 = series, 2 = films, 3 = Khmer. The same day always gives the same programme (random by date)."""
    rnd = random.Random(f"taprom-cinema-{day}")
    used = set(used)
    weekend = datetime.fromisoformat(day).weekday() in (4, 5)              # horror only Friday and Saturday, last show

    def take(cands: list[dict]) -> dict | None:
        f = draw(cands, used, rnd)
        if f:
            used.add(f["id"])
        return f
    calm = lambda fs: [f for f in fs if f["genre"] != "horror"]             # noqa: E731
    foreign = lambda fs: [f for f in fs if not f["khmer_made"]]             # noqa: E731
    khmer = lambda fs: [f for f in fs if f["khmer_made"]]                   # noqa: E731
    if first:
        used.add(first["id"])
    movies = [first] if first and not first["khmer_made"] else []
    while len(movies) < 3 and (f := take(calm(foreign(featured))) or take(calm(foreign(films)))):
        movies.append(f)
    own = [p for p in series if p.get("khmer_made")]
    other = [p for p in series if not p.get("khmer_made")]
    kh: list[dict] = [series_show(own[0], lengths, today)] if own else []
    if first and first["khmer_made"]:
        kh.append(first)
    while len(kh) < (2 if weekend else 3) and (f := take(calm(khmer(featured))) or take(calm(khmer(films)))):
        kh.append(f)
    if weekend and not any(k.get("genre") == "horror" for k in kh):
        h = take([f for f in khmer(featured) + khmer(films) if f["genre"] == "horror"])
        kh += [h] if h else []
    kh.sort(key=lambda k: k.get("genre") == "horror")                       # horror is always the last show
    halls = []
    for hid, shows in (("series", [series_show(p, lengths, today) for p in other[:3]]), ("films", movies), ("khmer", kh)):
        at, row = opens, []
        for s in shows:
            row.append({"at": at, **s})
            at = add_time(at, s["minutes"])
        halls.append({"id": hid, "shows": row})
    return {"date": day, "halls": halls}


def run(cfg: dict, picks: list[dict], old_watch: dict, today: str) -> dict | None:
    """Tonight's film for Watch tonight, and the programme of tonight and tomorrow (docs/cinema.json)."""
    cc = (cfg.get("watch") or {}).get("cinema") or {}
    if not cc.get("channels"):
        return None
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        old = {}
    days = {d["date"]: d for d in old.get("days") or []}
    shown = list(old.get("shown") or [])
    hidden = {W.video_id(h) or h for h in cfg["watch"].get("hide") or []}      # Mak's "hide this video" list
    featured, films = ([f for f in fs if f["id"] not in hidden] for fs in pool(cfg))
    alive = {f["id"]: f for f in featured + films}
    # a rerun on the same evening keeps the same film
    tonight = alive.get((old.get("tonight") or {}).get("id")) if (old.get("tonight") or {}).get("date") == today else None
    if not tonight:
        rnd = random.Random(f"taprom-film-{today}")
        gone = set(shown)
        weekend = datetime.fromisoformat(today).weekday() in (4, 5)
        ok = lambda fs: [f for f in fs if weekend or f["genre"] != "horror"]    # noqa: E731
        tonight = draw(ok(featured), gone, rnd) or draw(ok(films), gone, rnd) or draw(ok(films), set(), rnd)
    series = [p for p in picks if p["kind"] == "series" and p.get("episodes")]
    try:
        state = json.loads(W.STATE.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        state = {}
    for p in series:
        p["cine_ep"] = tonight_ep(p, (state.get(p.get("key") or "") or {}).get("nights") or [], today)
    ids = [e["id"] for p in series for e in p["episodes"] if e["n"] in (p["cine_ep"], p["cine_ep"] + 1, len(p["episodes"]))]
    try:
        lengths = {v["id"]: round(W.seconds(v["contentDetails"].get("duration", "")) / 60) for v in details(ids)}
    except Exception as e:  # noqa: BLE001
        log.warning("Cinema: episode lengths failed: %s", e)
        lengths = {}
    for p in series:
        p["audio"] = p.get("audio") or next((c.get("audio", "") for c in cfg["watch"].get("channels") or [] if c["name"] == p["channel"]), "")
    opens = cfg["watch"].get("opens", "19:00")
    tomorrow = (datetime.fromisoformat(today) + timedelta(days=1)).date().isoformat()
    # films seen in the last `rest_days` nights are not programmed again; Watch tonight's own film never comes back
    recent = {s["id"] for d in days.values() if d["date"] < today and (datetime.fromisoformat(today) - datetime.fromisoformat(d["date"])).days <= cc.get("rest_days", 30)
              for h in d["halls"] for s in h["shows"] if s["kind"] == "film"} | set(shown)
    d1 = build_day(today, series, featured, films, recent, lengths, opens, tonight)
    now_used = recent | {s["id"] for h in d1["halls"] for s in h["shows"] if s["kind"] == "film"}
    keep = [p for p in series if not p.get("pinned") or not pin_over(cfg, tomorrow, p)]
    d2 = build_day(tomorrow, keep, featured, films, now_used, lengths, opens, None, today=False)
    days = {k: v for k, v in days.items() if k < today and (datetime.fromisoformat(today) - datetime.fromisoformat(k)).days <= cc.get("rest_days", 30)}
    days |= {today: d1, tomorrow: d2}
    if tonight and tonight["id"] not in shown:
        shown.append(tonight["id"])
    OUT.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "opens": opens, "tonight": {"date": today, "id": (tonight or {}).get("id")},
                               "days": [days[k] for k in sorted(days)], "shown": shown[-1000:]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log.info("Cinema: tonight's film %s; %d shows tonight, %d tomorrow", (tonight or {}).get("title"), sum(len(h["shows"]) for h in d1["halls"]), sum(len(h["shows"]) for h in d2["halls"]))
    return tonight


def pin_over(cfg: dict, day: str, p: dict) -> bool:
    pins = (cfg.get("watch") or {}).get("pin") or []
    return any(str(x.get("until") or "9999") < day and re.search(x["words"], p["title"], re.I) for x in pins)
