"""Office watch (Mak, 23 Dec 2026): tells the editor when a government office posts news about passports, visas, fees,
documents, office places or paused services — so the checked answers of «សួរតាព្រហ្ម» stay right.

Reads the offices' public Telegram channels and Google News searches (config.yaml `office_watch`). Sends the editor the
links on Telegram, once a day at most. It NEVER publishes anything and never changes Ask: Mak checks first. No Gemini.
"""
from __future__ import annotations

import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from . import telegram
from .collect import TG_MSG, TG_POST, TG_TEXT, TG_TIME, UA, clean, google_news_url, parse_feed
from .common import DATA, log, read_json, write_json

STATE = DATA / "office_watch.json"
REPORT = DATA / "office_watch.md"
LABEL = {"fee": "💵 ថ្លៃសេវា / Fees", "pause": "⛔ ផ្អាក ឬប្តូរម៉ោង / Paused or changed hours", "docs": "📄 ឯកសារ / Documents",
         "place": "📍 ទីតាំង / Offices", "rule": "📜 វិធានថ្មី / New rules", "news": "📰 ព័ត៌មាន / News"}


def norm(text: str) -> str:
    """One spelling for the pairs Khmer writers mix: ផ្ដល់ / ផ្តល់, ឲ្យ / ឱ្យ; no invisible spaces."""
    t = re.sub("[\u200b-\u200d\ufeff]", "", text or "").replace("្ដ", "្ត").replace("ឲ្យ", "ឱ្យ").lower()
    return re.sub(r"(?<=[\u1780-\u17ff])\s+(?=[\u1780-\u17ff])", "", t)      # bold letters inside a word leave spaces


def body_only(text: str, cuts: list[str]) -> str:
    """The post without its standing footer (every GDI post ends with "ask us, free of charge ☎1271…")."""
    n = norm(text)
    at = [i for c in cuts if (i := n.find(norm(c))) > 0]
    return n[: min(at)] if at else n


def classify(text: str, cfg: dict) -> str | None:
    """The first kind of news (fee, pause, …) whose words are in the post — only if it is about a watched service."""
    n = body_only(text, cfg.get("footer") or [])
    if not any(norm(w) in n for w in cfg.get("about") or []):
        return None
    # routine visit reports repeat the same ID-card lines (free, documents…) every day: only a pause or a new rule counts
    routine = any(norm(w) in n[:700] for w in cfg.get("routine") or [])
    for kind, words in (cfg.get("kinds") or {}).items():
        if routine and kind not in ("pause", "rule"):
            continue
        if any(norm(w) in n for w in words):
            return kind
    return None


def parse(page: str) -> list[dict]:
    out = []
    for block in TG_MSG.findall(page):
        post, text, when = TG_POST.search(block), TG_TEXT.search(block), TG_TIME.search(block)
        if not (post and text):
            continue
        body = clean(text.group(1))
        out.append({"id": int(post.group(1).rsplit("/", 1)[-1]), "link": f"https://t.me/{post.group(1)}", "text": body,
                    "date": when.group(1)[:10] if when else ""})
    return out


def oldest(page: str) -> int | None:
    """The oldest post number on a page, photo-only posts included: a page of photos must not end the reading."""
    ids = [int(x.rsplit("/", 1)[-1]) for x in TG_POST.findall(page)]
    return min(ids) if ids else None


def _get(url: str) -> str:
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25).read().decode("utf-8", "replace")


def read_channel(handle: str, last_id: int, get=None, max_pages: int = 6) -> list[dict]:
    """Every post newer than last_id (the preview shows about 20 a page; a busy channel needs several pages)."""
    get, posts, before = get or _get, {}, None
    for _ in range(max_pages):
        page = get(f"https://t.me/s/{handle}" + (f"?before={before}" if before else ""))
        posts.update({p["id"]: p for p in parse(page)})
        low = oldest(page)
        if low is None or low <= last_id or (before and low >= before):
            break
        before = low
    return sorted((p for p in posts.values() if p["id"] > last_id), key=lambda p: -p["id"])


def headline(text: str) -> str:
    lines = [ln.strip() for ln in text.split("\n") if len(ln.strip()) > 15 and not ln.strip().startswith(("#", "http"))]
    t = (lines or [text.strip()])[0]
    return t if len(t) <= 160 else t[:157] + "…"


def search(cfg_all: dict, get=None, pages: int = 150, wait: float = 1.0, start: int | None = None) -> str:
    """Go back through a channel's OLD posts (once, by hand) and print those that match. Sends and saves nothing.
    Telegram's own search box does not work for Khmer (23 Dec: it returned the newest posts for every word)."""
    cfg, get, out = cfg_all.get("office_watch") or {}, get or _get, []
    for ch in cfg.get("channels") or []:
        before, n, day, hits = start, 0, "", []
        for _ in range(pages):
            try:
                page = get(f"https://t.me/s/{ch['handle']}" + (f"?before={before}" if before else ""))
            except Exception as e:  # noqa: BLE001
                out.append(f"stopped: {e}")
                break
            got, low = parse(page), oldest(page)
            if low is None or (before and low >= before):
                break
            before, n, day = low, n + len(got), min([p["date"] for p in got] + [day or "9999"])
            for p in got:
                if kind := classify(p["text"], cfg):
                    hits.append((p["id"], f"- [{kind}] {p['date']} {p['link']}\n  {body_only(p['text'], cfg.get('footer') or [])[:2500]}"))
            time.sleep(wait)
        out.append(f"## {ch['name']}: {n} posts read, back to {day}; {len(hits)} match")
        out += [h for _, h in sorted(hits, reverse=True)]
    return "\n".join(out)


def run(cfg_all: dict, get=None, news=None, send=None) -> list[dict]:
    cfg = cfg_all.get("office_watch") or {}
    if not cfg.get("enabled", True):
        return []
    send, now = send or telegram.send_message, datetime.now(timezone.utc)
    st = read_json(STATE, {})
    chans, seen = st.setdefault("channels", {}), set(st.get("news_seen") or [])
    found, warn = [], []
    for ch in cfg.get("channels") or []:
        c = chans.setdefault(ch["handle"], {})
        try:
            posts = read_channel(ch["handle"], c.get("last_id", 0), get, 6 if c.get("last_id") else 2)
            if not posts and not c.get("last_id"):
                raise ValueError("no posts in the public preview")
        except Exception as e:  # noqa: BLE001
            c["fails"] = c.get("fails", 0) + 1
            log.warning("Office watch: %s failed (%s), day %d", ch["name"], e, c["fails"])
            if c["fails"] == 3:                         # say it once, not every day
                warn.append(f"⚠️ {ch['name']}: channel not readable for 3 days — https://t.me/{ch['handle']}")
            continue
        c["fails"] = 0
        log.info("Office watch: %s — %d new posts", ch["name"], len(posts))
        if posts:
            c["last_id"], c["newest"] = posts[0]["id"], posts[0]["date"]
        for p in posts:
            if kind := classify(p["text"], cfg):
                found.append({"kind": kind, "office": ch["name"], "title": headline(p["text"]), "link": p["link"], "date": p["date"]})
    get_news = news or (lambda f: parse_feed(f, 24 * 8))
    for q in cfg.get("news") or []:
        for it in get_news({"name": f"Office watch – {q['q']}"[:44], "url": google_news_url(q["q"], "7d", q.get("edition", "kh")), "lang": q.get("lang", "km")}):
            t = norm(it["title"])
            if it["id"] in seen or not all(any(norm(w) in t for w in group) for group in q["must"]):
                continue
            seen.add(it["id"])
            found.append({"kind": "news", "office": it["source"], "title": it["title"], "link": it["link"], "date": (it["published"] or "")[:10]})
    order = {k: i for i, k in enumerate(LABEL)}
    found.sort(key=lambda f: f["date"], reverse=True)
    found.sort(key=lambda f: order.get(f["kind"], 9))
    show = found[: cfg.get("max_items", 12)]
    ok = True
    if show or warn:
        parts, kind = ["🏛 ដំណឹងស្ថាប័នរដ្ឋ / Office watch — សូមពិនិត្យ រួចកែចម្លើយ «សួរតាព្រហ្ម» បើចាំបាច់"], None
        for f in show:
            head = f"{LABEL.get(f['kind'], f['kind'])}\n" if f["kind"] != kind else ""
            kind = f["kind"]
            parts.append(f"{head}• {f['title']}\n  {f['office']} · {f['date']}\n  {f['link']}")
        if len(found) > len(show):
            parts.append(f"+{len(found) - len(show)} more: data/office_watch.md")
        ok = send("\n\n".join(parts + warn))
    lines = [f"- {f['date']} · {LABEL.get(f['kind'], f['kind'])} · {f['office']} · [{f['title']}]({f['link']})" for f in found]
    if not ok:                                           # not delivered: keep the old state, so tomorrow tries again
        log.warning("Office watch: %d items NOT sent, will try again", len(found))
        return found
    old = REPORT.read_text(encoding="utf-8").split("\n") if REPORT.exists() else []
    keep = [ln for ln in old if ln.startswith("- ") and ln not in lines]
    REPORT.write_text("# Office watch — links for the editor to check (never published)\n\n" + "\n".join((lines + keep)[:200]) + "\n", encoding="utf-8")
    st.update(updated=now.isoformat(timespec="seconds"), news_seen=sorted(seen)[-600:])
    write_json(STATE, st)
    log.info("Office watch: %d found, %d sent", len(found), len(show))
    return found


def ran_today() -> bool:
    """Already ran this Cambodia day?"""
    try:
        u = datetime.fromisoformat(read_json(STATE, {})["updated"])
    except (KeyError, ValueError):
        return False
    kh = timedelta(hours=7)
    return (u + kh).date() == (datetime.now(timezone.utc) + kh).date()
