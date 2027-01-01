"""News summaries written by Claude once a day (Mak, 1 Jan 2027: the paid Gemini is paused until he says yes).

  python -m khmerasian news-list            the stories that wait for a summary, with everything the outlets say
  python -m khmerasian news-save FILE.json  checks the summaries in FILE and keeps them in data/hand_briefs.json
  python -m khmerasian radar --hand         (GitHub, radar.yml hand=true) publishes them: photo, share card, site. No new search.

The same rules as for every story: 2+ outlets, not a repeat, no sport/politics/crime…, the same code check. What only Claude can do is in NEWS-DAILY.md."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .brief import background_ok, code_check, fix_facts, sentences, with_background
from .common import DATA, log, read_json, write_json

FILE = DATA / "hand_briefs.json"
NEED = ("title_km", "title_en", "brief_km", "brief_en")


def waiting(cfg: dict, data: dict | None = None, written: bool = False) -> list[dict]:
    """New topics good enough for the site that have no summary yet: the same bar as radar.publish."""
    from .dedupe import region
    from .radar import RADAR, blocked_here, skip_reason
    rc = cfg.get("radar") or {}
    data = data or read_json(RADAR, {})
    old = read_json(DATA.parent / "docs" / "radar.json", {}).get("stories") or []
    links = {r["link"] for o in old for r in o["refs"]}
    keys = {o["key"] for o in old} | {k for o in old for k in o.get("merged") or []} | (set() if written else set(read_json(FILE, {})))
    mins = rc.get("new_min_outlets", 3)
    # at most 24 hours old when it is chosen; a written one may wait a little longer for its publishing run
    newest = (datetime.fromisoformat(data["updated"]) - timedelta(hours=48 if written else rc.get("new_max_age_hours", 24))).isoformat()
    out = []
    for s in data.get("pool") or []:
        s = {**s, "region": region(s, cfg), "lang": s.get("lang") or "en", "_rank": len(out)}
        need = mins.get(s["region"], 3) if isinstance(mins, dict) else mins
        if s["key"] in keys or any(r["link"] in links for r in s["refs"]) or (s.get("latest") or "") < newest:
            continue
        if s.get("sensitive") and not rc.get("publish_sensitive", False):
            continue
        if not (s["outlets"] >= need or s["outlets"] >= 2 and s.get("official")):   # Mak's bar: Cambodia 3 (2 with state media), others 2
            continue
        if all(blocked_here(r["link"], cfg) for r in s["refs"]) or skip_reason(" ".join(r["title"] for r in s["refs"]), cfg):
            continue
        out.append(s)
    return out


def own_stories() -> list[dict]:
    """Stories Mak asked for himself that no news outlet reports (first: the song chart, 1 Jan 2027). Entry field `own` = {topics, countries, refs, media, song?}
    (song = YouTube id: a button to the song page with the song's place now; "1" = the button alone).
    Only on his word, never chosen by Claude: the 2-outlet rule stays for everything else."""
    return [{"key": k, "title": b["title_km"], "lang": "km", "outlets": len(b["own"]["refs"]), "topics": b["own"]["topics"], "countries": b["own"]["countries"], "region": "cambodia",
             "sensitive": False, "official": False, "refs": b["own"]["refs"], "media": b["own"].get("media") or [], "latest": b["written"], "first": b["written"], "own": True, **({"song": b["own"]["song"]} if b["own"].get("song") else {})}
            for k, b in read_json(FILE, {}).items() if b.get("own")]


def show(cfg: dict) -> None:
    old = sorted(read_json(DATA.parent / "docs" / "radar.json", {}).get("stories") or [], key=lambda o: o.get("published") or "", reverse=True)
    print("# ALREADY ON THE SITE (never write the same news again)")
    for o in old[:120]:
        print(f"- {(o.get('published') or '')[:10]} {o.get('title_en') or o['title']}")
    print("\n# WAITING FOR A SUMMARY, best first")
    for s in waiting(cfg):
        print(f"\n## {s['key']} | {s['region']} | {s['outlets']} outlets | {', '.join(s['topics'])} | {(s['latest'] or '')[:16]}")
        for r in s["refs"]:
            print(f"- {r['source']}: {r['title']}" + (f" | {' '.join(r['summary'].split())[:600]}" if r.get("summary") else "") + f"\n    {r['link'][:200]}")


def problems(b: dict, s: dict, cfg: dict) -> list[str]:
    """What the program can find. The meaning is checked by the writer, twice (NEWS-DAILY.md)."""
    miss = [k for k in NEED if not str(b.get(k) or "").strip()]
    if miss:
        return [f"missing: {', '.join(miss)}"]
    refs = s["refs"] + [{"source": x.get("source", ""), "title": x.get("text", ""), "link": x.get("link", "")} for x in b.get("read") or []]
    countries = [w for v in (cfg.get("countries") or {}).values() if isinstance(v, dict) for p in (v.get("en") or []) + [v.get("label", "")] for w in str(p).split()]
    out = code_check({k: b[k] for k in NEED}, refs, cfg.get("names") or [], countries)
    n_km, n_en = len(sentences(b["brief_km"], True)), len(sentences(b["brief_en"], False))
    if not 3 <= n_en + bool(b.get("background_en")) <= 5:
        out.append(f"{n_en} sentences: 3 to 5 with the background sentence")
    if n_km != n_en:
        out.append(f"{n_km} Khmer sentences, {n_en} English ones")
    if (b.get("background_km") or b.get("background_en")) and not background_ok(b.get("background_km") or "", b.get("background_en") or ""):
        out.append("the background sentence is not in order")
    return out


def save(cfg: dict, path: str) -> int:
    """FILE = {key: {title_km, title_en, brief_km, brief_en, background_km?, background_en?, photo_words, countries?: ["philippines"] (when the program missed the country), read?: [{source, title, link, text}]}}.
    `read` = an article really read, with the sentences used from it; it joins the story's list of sources. All or nothing."""
    import json
    from pathlib import Path
    new, by_key, bad = json.loads(Path(path).read_text(encoding="utf-8")), {s["key"]: s for s in waiting(cfg)}, 0
    for k, b in new.items():
        p = problems(b, b["own"] if b.get("own") else by_key[k], cfg) if k in by_key or b.get("own") else ["this story does not wait for a summary (see news-list)"]
        print(("✅ " if not p else "❌ ") + k + " " + str(b.get("title_en"))[:70] + "".join(f"\n   - {x}" for x in p))
        bad += bool(p)
    if bad:
        print(f"\nNothing saved: {bad} to correct.")
        return 1
    have = read_json(FILE, {})
    now = datetime.now(timezone.utc)
    for k, b in new.items():
        have[k] = {**{x: str(b.get(x) or "").strip() for x in NEED + ("background_km", "background_en", "photo_words")}, "by": "claude", "written": now.isoformat(timespec="seconds"),
                   **({"own": b["own"]} if b.get("own") else {}), **({"countries": b["countries"]} if b.get("countries") else {}),
                   **({"read": [{"source": r["source"], "title": r["title"], "link": r["link"]} for r in b["read"]]} if b.get("read") else {})}
    old = (now - timedelta(days=20)).isoformat()
    write_json(FILE, {k: v for k, v in have.items() if v.get("written", "9") >= old})
    return 0


def apply(stories: list[dict], report: list) -> int:
    """Gives the waiting stories their written summaries (called by radar.publish before the AI)."""
    from .brief import CHECK_V
    have, n = read_json(FILE, {}), 0
    for s in stories:
        b = have.get(s["key"])
        if not b or s.get("brief_km"):
            continue
        out = {k: b[k] for k in NEED}
        fix_facts(out)
        if b.get("background_km") and b.get("background_en"):
            out["brief_km"], out["brief_en"] = with_background(out["brief_km"], b["background_km"], True), with_background(out["brief_en"], b["background_en"], False)
            s.update(bg_km=b["background_km"], bg_en=b["background_en"])
        s.update(out, ai="claude", checked=True, check_v=CHECK_V)
        s.pop("ai_failed", None)
        seen = {r["link"] for r in s["refs"]} | {r["source"].lower() for r in s["refs"]}
        s["refs"] += [dict(r) for r in b.get("read") or [] if r["link"] not in seen and r["source"].lower() not in seen][: max(0, 8 - len(s["refs"]))]
        s["outlets"] = len(s["refs"])
        if b.get("countries"):
            s["countries"], s["region"] = b["countries"], "cambodia" if "cambodia" in b["countries"] else "asia"
        if b.get("photo_words"):
            s["photo_words"] = b["photo_words"]
        n += 1
        report.append(f"✅ {s['title_en'][:70]} (written by Claude)")
    if n:
        log.info("Summaries written by Claude: %d", n)
    return n


def song_week(state: dict | None = None) -> str:
    """The facts for the weekly song summary: each song's place on every stored day of the last 7 (the last chart read that day), newest chart first."""
    st = state or read_json(DATA / "bayon.json", {})
    charts, lib = st.get("song_chart") or {}, st.get("videos") or {}
    days = sorted(charts)[-7:]
    if not days:
        return "no chart stored"
    last, before = charts[days[-1]], {i for d in sorted(charts)[:-7] for i in charts[d]}
    out = [f"chart read at {st.get('chart_at')} (UTC) | {len(last)} songs | days: {', '.join(d[5:] for d in days)}", "place now | places per day | days as #1 | days on the chart | NEW = never on a stored chart before these days"]
    for i in dict.fromkeys(last + [i for d in reversed(days) for i in charts[d]]):       # each song once
        v, p = lib.get(i) or {}, [charts[d].index(i) + 1 if i in charts[d] else 0 for d in days]
        out.append(f"{'#%d' % (last.index(i) + 1) if i in last else 'out'} | {' '.join(str(x) if x else '-' for x in p)} | {p.count(1)} | {sum(map(bool, p))} | {'NEW' if before and i not in before else ''} | {i} | "
                   + (f"{v['title']} | {v.get('channel')} | posted {str(v.get('published'))[:16]} | {v.get('views')} views worldwide" if v else "not on our page (cover, foreign…): name it only after reading its YouTube title"))
    return "\n".join(out)
