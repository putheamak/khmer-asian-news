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
    head = re.sub(r"\[[^\]]*\]|ភាគទី|ភាគបញ្ចប់|\bEP\b|\bEpisode\b|\bEnd\b|[\d/#.:\-–]+", " ", head, flags=re.I)
    return re.sub(r"\s+", " ", head).strip().lower()


def choose(cands: list[dict], n: int, skip_words: list[str], hide: list[str] | None = None) -> list[dict]:
    """Full episodes/films only (no Shorts). Khmer-made first, then full episodes, then newest.
    One episode per series (the newest), and one per channel before a second from the same channel."""
    hidden = {video_id(h) or h for h in hide or []}
    ok = [c for c in cands if c.get("id") and c["id"] not in hidden and "/shorts/" not in c["link"]
          and not hits(skip_words, c["title"])]
    ok.sort(key=lambda c: (not c["khmer_made"], not c["episode"], _age(c)))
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


KINDS = {"series": "📺 Series", "film": "🎬 Movie night", "trailer": "🍿 Now in cinemas (trailers)"}
FIELDS = ("id", "title", "link", "channel", "country", "kind", "khmer_made", "published")


def candidates(cfg: dict) -> list[dict]:
    wc = cfg.get("watch") or {}
    out = []
    for ch in wc.get("channels") or []:
        if ch.get("enabled", True) is False:
            continue
        kind = ch.get("kind", "series")
        age = ch.get("max_age_hours") or (wc.get("max_age_hours", 336) if kind != "film" else 24 * 365 * 10)
        need = re.compile(ch["require"], re.I) if ch.get("require") else None
        for it in fetch_youtube(ch, age):
            if need and not need.search(it["title"]):
                continue
            out.append({"id": video_id(it["link"]), "title": it["title"], "link": it["link"], "channel": ch["name"],
                        "country": ch.get("country", ""), "kind": kind, "khmer_made": bool(ch.get("khmer_made")),
                        "episode": kind != "series" or bool(EPISODE.search(it["title"])), "published": it.get("published")})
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
    hide = wc.get("hide") or []
    skip = wc.get("skip_words") or []
    picks = []
    for kind, n in (wc.get("sections") or {"series": 3, "film": 1, "trailer": 3}).items():
        pool = [c for c in cands if c["kind"] == kind]
        if kind == "film":                     # a film is shown once, then never again
            pool = [c for c in pool if c["id"] not in shown or c["id"] in {p["id"] for p in old.get("picks") or []
                                                                           if old.get("date") == today}]
        picks += choose(pool, n, [w for w in skip if not (kind == "trailer" and w in ("trailer", "teaser"))], hide)
    if old.get("date") == today:
        previous = old.get("previous")
    else:
        previous = {k: old.get(k) for k in ("date", "picks")} if old.get("picks") else None
    shown = (shown + [p["id"] for p in picks if p["kind"] == "film" and p["id"] not in shown])[-500:]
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
                lines += ["", label] + [f"• {p['title']}\n  {p['channel']}{' · Khmer-made' if p['khmer_made'] else ''} · {p['link']}" for p in ps]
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
