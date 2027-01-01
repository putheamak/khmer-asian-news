"""Talking-points radar for Khmer-Asian News. No AI.

Every scan:
1. tag each headline with its topics (economy, invest, travel, useful, people) and countries;
2. drop what is not ours (sport, party politics, crime, celebrities, betting, financial tips);
3. group the same story from different outlets (Khmer and English separately);
4. count INDEPENDENT outlets: brands with one owner (config `owners`) count once;
5. score the heat: outlets, growth since the last scan, freshness, regional reach, Facebook tips, Cambodia;
6. pick a varied list (daily mix: money, travel, useful, people), Khmer first, then English;
7. send the digest to Telegram and save data/radar.json and data/radar.md.
"""
from __future__ import annotations

import json
import math
import re
from urllib.parse import urlparse
from datetime import datetime, timedelta, timezone

from .common import DATA, log, read_json, short_hash, write_json
from .photos import add_photos, pick_embed
from .text import hits, tokens

RADAR = DATA / "radar.json"
FLAG = {"km": "🇰🇭", "en": "🇬🇧"}


# ---------- tagging ----------
def tag(it: dict, cfg: dict) -> dict:
    text = f"{it['title']} {it.get('summary', '')}"
    topics = [name for name, spec in (cfg.get("topics") or {}).items()
              if hits(spec.get("en", []) + spec.get("km", []), it["title"])]
    if not topics and it.get("topic_hint"):
        topics = [it["topic_hint"]]
    countries = [name for name, spec in (cfg.get("countries") or {}).items()
                 if hits(spec.get("en", []) + spec.get("km", []), text)]
    it["topics"], it["countries"] = topics, countries
    it["skip"] = skip_reason(it["title"], cfg)
    it["sensitive"] = bool(hits(cfg.get("sensitive") or [], it["title"]))
    return it


def skip_reason(title: str, cfg: dict) -> str | None:
    for name, spec in (cfg.get("skip") or {}).items():
        unless = spec.get("unless", [])
        if name == "outside_region":                 # a Cambodian place in the headline always keeps it (9 Dec)
            kh = (cfg.get("countries") or {}).get("cambodia") or {}
            unless = list(unless) + (kh.get("en") or []) + (kh.get("km") or [])
        if hits(spec.get("words", []), title) and not hits(unless, title):
            return name
    return None


# ---------- independent outlets ----------
def outlet_key(source: str, link: str, cfg: dict) -> str:
    """One key per independent outlet. Brands listed under one owner in config `owners` share one key."""
    host = ""
    if "//" in (link or ""):
        host = link.split("/")[2].lower()
        host = host.removeprefix("www.").removeprefix("m.")
        if "news.google." in host or host in ("t.me", "youtube.com", "youtu.be"):   # platforms, not outlets
            host = ""
    name = (source or "").lower().strip()
    for owner, names in (cfg.get("owners") or {}).items():
        if any(n.lower() in name or (host and n.lower() in host) for n in names):
            return f"owner:{owner}"
    if host:
        return host
    return re.sub(r"^https?://(www\.)?|/+$|\s+[–-]\s+.*$", "", name)


def is_weak(source: str, link: str, cfg: dict) -> bool:
    """A weak source (Mak, 9 Dec 22:35): apps, aggregators, press-release reprints, statistics/blog and very small sites.
    Shown as an extra link under a story, but NEVER counted toward the 'at least 2 real outlets' rule."""
    text = f"{source or ''} {link or ''}".lower()
    return any(w.lower() in text for w in cfg.get("weak_sources") or [])


def real_outlets(refs: list[dict], cfg: dict) -> int:
    """Independent REAL outlets among a story's links (weak sources and Facebook tips do not count)."""
    return len({outlet_key(r["source"], r["link"], cfg) for r in refs
                if r.get("origin") != "tip" and not is_weak(r["source"], r["link"], cfg)})


KHMER = re.compile(r"[\u1780-\u17FF]")


def has_word(text: str, words) -> bool:
    """16 Dec (audit): English words match WHOLE words ("visa" not in "Visayas"); "x*" = a word starting with x.
    Khmer has no spaces between words, so Khmer words match as written."""
    for w in words or []:
        w = str(w).lower().strip()
        if not w:
            continue
        if KHMER.search(w):
            if w in text:
                return True
        elif re.search(r"(?<![\w])" + re.escape(w.rstrip("*")) + ("" if w.endswith("*") else r"(?![\w])"), text):
            return True
    return False


def blocked_here(link: str, cfg: dict) -> bool:
    """A site readers in Cambodia cannot open (Mak, 16 Dec: Thai news sites)."""
    host = (urlparse(link or "").hostname or "").lower()
    return bool(host) and any(host == b.lstrip(".") or host.endswith("." + b.lstrip(".")) or (b.startswith(".") and host.endswith(b))
                              for b in ((cfg.get("radar") or {}).get("blocked_in_cambodia") or []))


def is_critical(s: dict, lead: dict, cfg: dict) -> bool:
    """Critical story with ONE real outlet (Mak, 9 Dec 22:40): allowed only if the outlet is strong (state media,
    official government site, wire agency, trusted regional outlet) AND the story is something readers need now
    (scam warning, disaster/severe weather, health alert, official rule or price change that affects people).
    16 Dec (Mak + audit, stricter): whole-word keywords in the story's own headline + the lead outlet's description
    only; never party politics; the one outlet must be readable in Cambodia."""
    cc = (cfg.get("radar") or {}).get("critical_single") or {}
    if not cc.get("enabled") or s["sensitive"]:
        return False
    if blocked_here(lead.get("link"), cfg):
        return False
    src = f"{lead.get('source') or ''} {lead.get('link') or ''}".lower()
    official = any(outlet_key(lead.get("source"), lead.get("link"), cfg) == f"owner:{o}" for o in cfg.get("official_outlets") or [])
    strong = official or any(w.lower() in src for w in (cc.get("sources") or []) + ((cfg.get("radar") or {}).get("trusted_single") or []))
    text = " ".join([s["title"], lead.get("title") or "", lead.get("summary") or ""]).lower()
    if has_word(text, ((cfg.get("skip") or {}).get("party_politics") or {}).get("words") or []):
        return False
    if has_word(text, cc.get("not_urgent") or []):       # 23 Dec: "flood-hit schools reopened" is not an alert
        return False
    cambodia = "cambodia" in [str(c).lower() for c in s.get("countries") or []] or "cambodia" in text or "កម្ពុជា" in text
    return strong and (has_word(text, cc.get("keywords") or []) or (cambodia and has_word(text, cc.get("keywords_cambodia") or [])))


# ---------- grouping ----------
class _Weights:
    """How much each headline word says about WHICH story it is: rare words (names, numbers) weigh a lot,
    words found in many of today's headlines ('Cambodia', 'inflation', 'November') weigh little."""

    def __init__(self, items: list[dict]):
        import math
        from collections import Counter
        self.df = Counter(w for it in items for w in tokens(it["title"]))
        n = max(200, len(items))     # small test sets behave like a real run (~1,500 headlines)
        self.idf = lambda w: math.log((n + 1) / (self.df[w] + 0.5))

    def score(self, ta: frozenset, tb: frozenset) -> float:
        shared = ta & tb
        if not shared:
            return 0.0
        wa, wb = sum(map(self.idf, ta)), sum(map(self.idf, tb))
        return sum(map(self.idf, shared)) / max(1e-9, min(wa, wb))


def title_countries(title: str, cfg: dict) -> set[str]:
    return {name for name, spec in (cfg.get("countries") or {}).items() if hits(spec.get("en", []) + spec.get("km", []), title)}


def same_story(a: dict, b: dict, w: "_Weights", cfg: dict | None = None) -> bool:
    """Two headlines are one story when they share enough of their DISTINCTIVE words, and do not name
    different countries (Laos inflation is not Indonesia inflation)."""
    if a["lang"] != b["lang"]:
        return False
    if cfg is not None:
        ca, cb = title_countries(a["title"], cfg) - {"cambodia"}, title_countries(b["title"], cfg) - {"cambodia"}
        if ca and cb and not (ca & cb):
            return False
    ta, tb = tokens(a["title"]), tokens(b["title"])
    if min(len(ta), len(tb)) < 4:                  # 'International', 'ASEAN Investment Forum': too short to know
        from rapidfuzz import fuzz
        return fuzz.ratio(a["title"].lower(), b["title"].lower()) >= 92
    need = 3 if a["lang"] == "km" else 2           # Khmer splits into more, shorter words
    if len(ta & tb) >= need and w.score(ta, tb) >= 0.55:
        return True
    from rapidfuzz import fuzz                     # near-identical wording of a full headline
    return min(len(ta), len(tb)) >= 4 and fuzz.token_sort_ratio(a["title"].lower(), b["title"].lower()) >= 90


def group(items: list[dict], cfg: dict) -> list[dict]:
    weights = _Weights(items)
    groups: list[dict] = []
    newest = sorted(items, key=lambda x: x.get("published") or "", reverse=True)
    for it in sorted(newest, key=lambda x: x["origin"] == "tip"):      # news first (newest leads), tips last
        # a headline joins a story if it matches ANY headline already in it (outlets word the same news differently)
        g = next((g for g in groups if any(same_story(m, it, weights, cfg) for m in g["members"])), None)
        if g is None:
            g = {"lead": it, "members": [], "lang": it["lang"], "refs": [], "outlets": set(), "tips": 0, "media": [],
                 "topics": [], "countries": [], "sensitive": False, "latest": None}
            groups.append(g)
        g["members"].append(it)
        if it["origin"] == "tip":
            g["tips"] += 1
        else:
            k = outlet_key(it["source"], it["link"], cfg)
            if k not in g["outlets"] and not is_weak(it["source"], it["link"], cfg):   # weak sources never count
                g["outlets"].add(k)
        if not any(r["link"] == it["link"] for r in g["refs"]):
            g["refs"].append({"source": it["source"], "link": it["link"], "title": it["title"], "origin": it["origin"],
                              "summary": (it.get("summary") or "")[:300]})
        if it.get("media") and not any(m["link"] == it["link"] for m in g["media"]):
            g["media"].append({"type": it["media"], "link": it["link"], "source": it["source"],
                               "published": it.get("published"), **({"views": it["views"]} if it.get("views") else {})})
        for t in it["topics"]:
            if t not in g["topics"]:
                g["topics"].append(t)
        for c in it["countries"]:
            if c not in g["countries"]:
                g["countries"].append(c)
        g["sensitive"] = g["sensitive"] or it["sensitive"]
        if it.get("published") and (not g["latest"] or it["published"] > g["latest"]):
            g["latest"] = it["published"]
    return groups


# ---------- ranking ----------
def heat(n: int, growth: int, age_h: float, countries: list[str], tips: int, w: dict) -> float:
    real = [c for c in countries if c != "asean"]
    return round(w.get("outlet", 2) * n
                 + w.get("growth", 1.5) * max(growth, 0)
                 + max(0.0, w.get("fresh", 2) - age_h / 12)
                 + (w.get("regional", 3) if len(real) >= 3 or "asean" in countries else 0)
                 + w.get("tip", 2) * tips
                 + (w.get("cambodia", 1) if "cambodia" in countries else 0), 2)


def yt_bonus(yt: dict | None, w: dict) -> float:
    """«📺 មាននៅលើ YouTube»: a story many Cambodians watch on the TV channels' YouTube ranks a bit higher."""
    v = (yt or {}).get("views") or 0
    return round(w.get("youtube", 1) * min(1.0, math.log10(1 + v) / 5), 2) if v else 0.0


def rank(cfg: dict, items: list[dict], prev: dict | None = None) -> dict:
    rc = cfg.get("radar") or {}
    w = rc.get("weights") or {}
    prev_n = {s["key"]: s["outlets"] for s in (prev or {}).get("all", [])}
    now = datetime.now(timezone.utc)
    kept = []
    for it in items:
        tag(it, cfg)
        if it["skip"]:
            log.info("Skipped (%s): %s", it["skip"], it["title"][:90])
            continue
        if rc.get("require_topic", True) and not it["topics"]:
            continue
        kept.append(it)
    stories, tips_only, singles, critical = [], [], [], []
    trusted = [t.lower() for t in rc.get("trusted_single") or []]
    for g in group(kept, cfg):
        it, n = g["lead"], len(g["outlets"])
        key = short_hash(g["lang"] + "|" + " ".join(sorted(tokens(it["title"]))[:6]))
        age_h = 24.0
        if g["latest"]:
            try:
                age_h = (now - datetime.fromisoformat(g["latest"])).total_seconds() / 3600
            except ValueError:
                pass
        if age_h > rc.get("max_age_hours", 48):
            continue
        growth = n - prev_n.get(key, n)
        # 22 Dec (Mak): "Also on YouTube" — the most-watched TV video of this story; a SECOND signal only (a story still
        # needs 2 real outlets): up to +`youtube` heat at 100,000 views
        yt = max((m for m in g["media"] if "youtube.com" in (m.get("link") or "") or "youtu.be" in (m.get("link") or "")),
                 key=lambda m: m.get("views") or 0, default=None)
        s = {"key": key, "title": it["title"], "lang": g["lang"], "outlets": n, "growth": growth, "tips": g["tips"],
             "topics": g["topics"], "countries": g["countries"], "sensitive": g["sensitive"],
             "heat": round(heat(n, growth, age_h, g["countries"], g["tips"], w) + yt_bonus(yt, w), 2), "latest": g["latest"], "refs": one_per_outlet(g["refs"], cfg)[:12],
             "media": sorted(g["media"], key=lambda m: m.get("published") or "", reverse=True)[:4],
             "official": any(f"owner:{o}" in g["outlets"] for o in cfg.get("official_outlets") or []),
             **({"youtube": {"link": yt["link"], "source": yt["source"], "views": yt.get("views", 0)}} if yt else {})}
        if n >= rc.get("min_outlets", 2):
            stories.append(s)
        elif g["tips"]:
            s["needs_source"] = True                    # a Facebook signal with no (or one) news outlet yet
            tips_only.append(s)
        elif (n == 1 and g["lang"] == "en" and not g["sensitive"] and age_h <= rc.get("new_max_age_hours", 24)
              and any(t in (it.get("source") or "").lower() for t in trusted)):
            s["single"] = True                          # one major regional outlet: a candidate for Asia / Western
            singles.append(s)
        if (n == 1 and not g["tips"] and age_h <= rc.get("new_max_age_hours", 24) and is_critical(s, it, cfg)):
            critical.append({**s, "critical": True})
    stories.sort(key=lambda s: -s["heat"])
    lists = {lang: pick(stories, lang, cfg) for lang in rc.get("languages", ["km", "en"])}
    return {"updated": now.isoformat(timespec="seconds"), "lists": lists,
            "tips": sorted(tips_only, key=lambda s: -s["heat"])[:5],
            "singles": sorted(singles, key=lambda s: -s["heat"])[: rc.get("singles_pool", 80)],
            "critical": sorted(critical, key=lambda s: -s["heat"])[:20],
            "all": [{"key": s["key"], "outlets": s["outlets"]} for s in stories],
            # every story with 2+ outlets, hottest first: the website chooses its NEW stories from all of them, not only
            # from the digest's short lists (Mak, 6 Dec: those lists were full of stories already on the site, so a run
            # added 0 new stories although 49 were found)
            "pool": stories[: rc.get("pool_max", 150)]}


def pick(stories: list[dict], lang: str, cfg: dict) -> list[dict]:
    """A varied list: first the best story of each daily-mix topic (if one exists), then the hottest of the rest,
    with at most N stories per topic and per country."""
    rc = cfg.get("radar") or {}
    top = rc.get("top", {}).get(lang, 5) if isinstance(rc.get("top"), dict) else rc.get("top", 5)
    per_topic, per_country = rc.get("max_per_topic", 2), rc.get("max_per_country", 2)
    cam = rc.get("max_cambodia", 3)
    country_cap = {"cambodia": cam.get(lang, 3) if isinstance(cam, dict) else cam}
    pool = [s for s in stories if s["lang"] == lang]
    picked: list[dict] = []
    used_t: dict[str, int] = {}
    used_c: dict[str, int] = {}

    def fits(s):
        if s in picked:
            return False
        if s["topics"] and used_t.get(s["topics"][0], 0) >= per_topic:
            return False
        return all(used_c.get(c, 0) < country_cap.get(c, per_country) for c in s["countries"] if c != "asean")

    def take(s):
        picked.append(s)
        if s["topics"]:
            used_t[s["topics"][0]] = used_t.get(s["topics"][0], 0) + 1
        for c in s["countries"]:
            used_c[c] = used_c.get(c, 0) + 1

    for topic in rc.get("daily_mix", []):
        best = next((s for s in pool if topic in s["topics"] and fits(s)), None)
        if best and len(picked) < top:
            take(best)
    for s in pool:
        if len(picked) >= top:
            break
        if fits(s):
            take(s)
    picked.sort(key=lambda s: -s["heat"])
    return picked


# ---------- output ----------
def _line(i, s, cfg) -> list[str]:
    names = {k: v.get("label", k) for k, v in (cfg.get("topics") or {}).items()}
    cnames = {k: v.get("label", k) for k, v in (cfg.get("countries") or {}).items()}
    topic = " · ".join(names.get(t, t) for t in s["topics"][:2]) or "—"
    where = ", ".join(cnames.get(c, c) for c in s["countries"][:4]) or "—"
    rise = f", +{s['growth']} since last scan" if s.get("growth", 0) > 0 else ""
    extra = (" · 🏛 state media confirms" if s.get("official") else "") + (" · 📘 Facebook tip" if s.get("tips") else "") + (" · ⚠️ sensitive: check carefully" if s["sensitive"] else "")
    src = ", ".join(dict.fromkeys(r["source"] for r in s["refs"]))
    media = s.get("media") or []
    out = [f"{i}. {s['title']}", f"   {s['outlets']} outlet(s){rise} · {topic} · {where}{extra}", f"   {src[:160]}"]
    if media:
        out.append("   " + " ".join(("🎬 " if m["type"] == "video" else "📷 ") + m["link"] for m in media[:2]))
    return out + [""]


def message(data: dict, cfg: dict) -> str:
    out = ["📰 KHMER-ASIAN NEWS · TALKING POINTS", ""]
    n = 0
    for lang, title in (("km", "🇰🇭 ខ្មែរ (Khmer)"), ("en", "🇬🇧 English")):
        lst = data["lists"].get(lang) or []
        if not lst:
            continue
        out += [title, ""]
        for s in lst[: (cfg.get("radar") or {}).get("digest_top", 5)]:
            n += 1
            out += _line(n, s, cfg)
    if data.get("tips"):
        out += ["📘 FACEBOOK TIPS (need a news source before writing)", ""]
        for i, s in enumerate(data["tips"], 1):
            out += _line(f"F{i}", s, cfg)
    if n == 0 and not data.get("tips"):
        out += ["No talking points with 2+ independent outlets right now."]
    out += ["Full list with links: data/radar.md in the repository."]
    return "\n".join(out)


def save_md(data: dict, cfg: dict) -> None:
    rows = [f"# Khmer-Asian News · talking points ({data['updated']} UTC)", "",
            "Stories several independent outlets are covering now. Khmer first, then English.", ""]
    n = 0
    for lang, title in (("km", "Khmer"), ("en", "English")):
        rows += [f"## {title}", ""]
        for s in data["lists"].get(lang) or []:
            n += 1
            flags = (" · 🏛 state media" if s.get("official") else "") + (" · Facebook tip" if s.get("tips") else "") + (" · ⚠️ sensitive" if s["sensitive"] else "")
            rows.append(f"{n}. **{s['title']}** ({s['outlets']} outlets · {', '.join(s['topics'])} · "
                        f"{', '.join(s['countries']) or '—'}{flags})")
            rows += [f"   - [{r['source']}]({r['link']})" for r in s["refs"][:6] if r["link"]]
            for m in s.get("media") or []:
                rows.append(f"   - {'🎬 video' if m['type'] == 'video' else '📷 photo'} to embed (credit {m['source']}): {m['link']}")
        rows.append("")
    if data.get("tips"):
        rows += ["## Facebook tips that need a news source", ""]
        for i, s in enumerate(data["tips"], 1):
            rows.append(f"F{i}. **{s['title']}** ({s['outlets']} news outlet(s))")
            rows += [f"   - [{r['source']}]({r['link']})" for r in s["refs"][:6] if r["link"]]
    (DATA / "radar.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def one_per_outlet(refs: list[dict], cfg: dict) -> list[dict]:
    """Every outlet's first headline, then the rest (TVK posts the same story on TV, Telegram and its website)."""
    seen, first, rest = set(), [], []
    for r in refs:
        k = outlet_key(r["source"], r["link"], cfg)
        (rest if k in seen else first).append(r)
        seen.add(k)
    return first + rest


def merge_languages(stories: list[dict], cfg: dict) -> list[dict]:
    """The same event reported by Khmer outlets and by English outlets becomes ONE story (with summaries, both show
    on both language pages). Matched on the English headlines the summary writer gives both."""
    w = _Weights([{"title": s.get("title_en") or s["title"]} for s in stories])
    keep: list[dict] = []
    for s in sorted(stories, key=lambda s: -s["outlets"]):
        if s.get("title_en"):
            twin = next((k for k in keep if k.get("title_en") and k["lang"] != s["lang"]
                         and same_story({"title": k["title_en"], "lang": "en"}, {"title": s["title_en"], "lang": "en"}, w, cfg)), None)
            if twin:
                have = {outlet_key(r["source"], r["link"], cfg) for r in twin["refs"]}
                twin["refs"] += [r for r in s["refs"] if outlet_key(r["source"], r["link"], cfg) not in have]
                twin["outlets"] = len(twin["refs"])
                twin["latest"] = max(twin["latest"] or "", s["latest"] or "")
                twin.setdefault("merged", []).append(s["key"])
                continue
        keep.append(s)
    return sorted(keep, key=lambda s: s["latest"] or "", reverse=True)


def publish(data: dict, cfg: dict, only_hand: bool = False) -> dict:
    """docs/radar.json: the talking points shown on the website (ព័ត៌មានថ្មីៗ). Only what the site needs.
    ⚠️ sensitive stories (border, military, land…) stay off the site unless `radar: publish_sensitive: true`."""
    from .dedupe import dedupe, pick_by_quota, region
    rc = cfg.get("radar") or {}
    out = []
    sea = set((cfg.get("countries") or {}).keys())
    path = DATA.parent / "docs" / "radar.json"
    old = read_json(path, {}).get("stories") or []
    known_links = {r["link"] for o in old for r in o["refs"]}
    known_keys = {o["key"] for o in old} | {k for o in old for k in o.get("merged") or []}
    cands = []
    pool = data.get("pool")
    source = ({"all": pool} if pool is not None else data["lists"]).items()
    for lang, lst in source:                         # hottest first (whole pool), or the digest lists (old data)
        for i, s in enumerate(lst):
            lang = s.get("lang") or lang
            if s["sensitive"] and not rc.get("publish_sensitive", False):
                continue
            s = {**s, "lang": lang, "_rank": i}
            s["region"] = region(s, cfg)
            # a story already on the site (same key, or one of its links) is an update, not a new topic:
            # it never takes one of this run's places
            s["_known"] = s["key"] in known_keys or any(r["link"] in known_links for r in s["refs"])
            cands.append(s)
    cands.sort(key=lambda s: (s["_rank"], -s["outlets"]))
    # quality bar for a NEW topic: 3+ independent outlets, or 2 when one of them is state media (official facts)
    mins = rc.get("new_min_outlets", 3)
    q_of = (lambda r: mins.get(r, 3)) if isinstance(mins, dict) else (lambda r: mins)
    # and it must be today's news: its newest headline at most `new_max_age_hours` old (default 24)
    newest_ok = (datetime.fromisoformat(data["updated"]) - timedelta(hours=rc.get("new_max_age_hours", 24))).isoformat()
    fresh = [c for c in cands if not c["_known"] and (c["outlets"] >= q_of(c["region"]) or (c["outlets"] >= 2 and c.get("official")))
             and (c.get("latest") or "") >= newest_ok]
    chosen = [c for c in cands if c["_known"]] + pick_by_quota(fresh, cfg)
    # Asia / Western places still empty: few foreign stories are reported by 3 outlets, so the AI editor picks the
    # most useful stories reported by ONE major regional outlet (CNA, Straits Times, Bangkok Post…). They pass the
    # same fact checks and show "1 outlet".
    from .dedupe import fill_from_singles
    chosen += fill_from_singles(chosen, data.get("singles") or [], old, known_links, cfg)
    # Critical news with ONE strong real outlet (Mak, 9 Dec 22:40): at most `max_per_day`, labelled "single source"
    cc = rc.get("critical_single") or {}
    if cc.get("enabled"):
        day = (datetime.fromisoformat(data["updated"]) + timedelta(hours=7)).date().isoformat()   # Cambodia day
        # counted by the day WE published it, Cambodia time (16 Dec audit: the outlet's own time let 3 through on 12 and 15 Dec)
        used = sum(1 for o in old if o.get("critical") and (datetime.fromisoformat(o.get("published") or o.get("first") or o["latest"]) + timedelta(hours=7)).date().isoformat() == day)
        have = {c["key"] for c in chosen} | {r["link"] for c in chosen for r in c["refs"]}
        for c in data.get("critical") or []:
            if used >= cc.get("max_per_day", 2):
                break
            if c["key"] in known_keys or c["key"] in have or any(r["link"] in known_links or r["link"] in have for r in c["refs"]):
                continue
            if (c.get("latest") or "") < newest_ok or (c["sensitive"] and not rc.get("publish_sensitive", False)):
                continue
            chosen.append({**c, "region": region(c, cfg), "_known": False})
            used += 1
    # 1 Jan 2027: stories Claude wrote a summary for (data/hand_briefs.json) always get their place
    from .hand import FILE as HAND, apply as hand_apply, own_stories, waiting
    hand = set(read_json(HAND, {}))
    have = {c["key"] for c in chosen}
    chosen += [{**c, "_known": False} for c in waiting(cfg, data, written=True) if c["key"] in hand and c["key"] not in have]
    chosen += [{**o, "_known": False} for o in own_stories() if o["key"] not in known_keys]   # 1 Jan 18:40: a story Mak ordered himself (the song chart)
    if only_hand:                                    # no search and no AI writing in this run: only the written ones are new
        chosen = [c for c in chosen if c["_known"] or c["key"] in hand]
    for s in chosen:
        lang = s["lang"]
        if True:
            seen, refs = set(), []
            for r in s["refs"]:                      # one headline per outlet, newest first as grouped
                k = outlet_key(r["source"], r["link"], cfg)
                if k in seen or r.get("origin") == "tip":
                    continue
                seen.add(k)
                refs.append({"source": r["source"], "title": r["title"], "link": r["link"], "summary": r.get("summary", "")})
            # 16 Dec (Mak): references readers in Cambodia can open come first; none readable → not published
            refs.sort(key=lambda r: blocked_here(r["link"], cfg))
            if refs and all(blocked_here(r["link"], cfg) for r in refs) and not s.get("_known"):
                log.info("not published (all sources blocked in Cambodia): %s", s["title"][:80])
                continue
            out.append({"key": s["key"], "lang": lang, "title": s["title"], "outlets": s["outlets"],
                        "topics": s["topics"], "countries": s["countries"], "official": s.get("official", False),
                        "latest": s["latest"], "first": s["latest"], "refs": refs[:8],
                        # one photo per story: an original post we may embed (photos.py: Telegram photo > YouTube > Telegram video)
                        "media": pick_embed(s["media"]), "region": s["region"], **({"single": True} if s.get("single") else {}),
                        **({"critical": True} if s.get("critical") else {}),
                        **({"own": True} if s.get("own") else {}), **({"song": s["song"]} if s.get("song") else {}), **({"yt": s["youtube"]} if s.get("youtube") else {})})
    for s in out:
        s["outlets"] = len(s["refs"])                # the number readers can count in the list
        s["global"] = not (set(s["countries"]) & sea)
    kept = editor_kept(cfg)                          # stories Mak corrected by hand (⋯ → ✏️): his decision, they stay
    keep_days = rc.get("archive_days", 14)
    cutoff = (datetime.fromisoformat(data["updated"]) - timedelta(days=keep_days)).isoformat()
    links = {r["link"]: s["key"] for s in out for r in s["refs"]}
    merged = {s["key"]: s for s in out}
    for o in old:
        k = o["key"] if o["key"] in merged else next((links[r["link"]] for r in o["refs"] if r["link"] in links), None) \
            or next((m for m in o.get("merged") or [] if m in merged), None)
        if k:                                        # same story seen again: keep every outlet, newest time
            n = merged[k]
            have = {outlet_key(r["source"], r["link"], cfg) for r in n["refs"]}
            n["refs"] += [r for r in o["refs"] if outlet_key(r["source"], r["link"], cfg) not in have][: max(0, 8 - len(n["refs"]))]
            n["outlets"] = len(n["refs"])
            if o.get("critical") and real_outlets(n["refs"], cfg) < 2:
                n["critical"] = True                 # still one real outlet: keeps its "single source" label
            elif real_outlets(n["refs"], cfg) >= 2:
                n.pop("critical", None)              # a second real outlet joined: a normal story now
            n["first"] = min(o.get("first") or o["latest"], n.get("first") or n["latest"])
            if k != o["key"]:                        # the story keeps its first key (and its comments, likes)
                merged.pop(k)
                n["merged"] = sorted(set(o.get("merged") or []) | {k})
                n["key"] = o["key"]
                merged[o["key"]] = n
                links.update({r["link"]: o["key"] for r in n["refs"]})
            for f in ("merged", "updated", "photo", "photo_words", "photo_tried"):
                if o.get(f) and not n.get(f):
                    n[f] = o[f]
        elif (not o.get("own") and real_outlets(o.get("refs") or [], cfg) < (1 if o.get("critical") else rc.get("min_outlets_site", 2))
              and not ({o["key"], *(o.get("merged") or [])} & kept)   # Mak's hand-corrected story stays (9 Dec 22:49)
              # stories already on the site before the weak-source rule keep the old count (Mak, 9 Dec 22:56: keep them)
              and not ((o.get("published") or o.get("first") or "9") < rc.get("weak_rule_since", "") and len(o.get("refs") or []) >= rc.get("min_outlets_site", 2))):
            pass                                     # Mak, 5 Dec: every story on the site needs 2+ independent outlets
        elif not o.get("own") and skip_reason(" ".join([o.get("title") or "", o.get("title_en") or ""] + [r["title"] for r in o["refs"]]), cfg):
            pass                                     # a story our rules now exclude (e.g. party politics) leaves the site
        elif (o.get("latest") or "") >= cutoff and (rc.get("publish_sensitive", False) or not hits(
                cfg.get("sensitive") or [], " ".join([o.get("title") or "", o.get("title_en") or ""] + [r["title"] for r in o["refs"]]))):
            merged[o["key"]] = o                     # (a story that is now ⚠️ under new rules leaves the site)
    stories = sorted(merged.values(), key=lambda s: s["latest"] or "", reverse=True)[: rc.get("archive_max", 200)]
    from .brief import add_briefs, fix_facts                    # AI summaries (labelled), only if GEMINI_API_KEY is set
    old_by_key = {o["key"]: o for o in old}
    for s in stories:                                # keep summaries already written AND checked (since 4 Dec)
        o = old_by_key.get(s["key"]) or s
        if o.get("brief_km") and not o.get("checked"):
            for k in ("title_km", "title_en", "brief_km", "brief_en", "ai"):
                s.pop(k, None)                       # written before the checks: write it again, with checks
            continue
        if o is not s and o.get("brief_km") and not s.get("brief_km"):
            for k in ("title_km", "title_en", "brief_km", "brief_en", "ai", "checked", "check_v", "published"):
                if k in o:
                    s[k] = o[k]
        if o is not s and o.get("ai_failed") and not s.get("brief_km"):
            s["ai_failed"] = o["ai_failed"]
    report: list[str] = []
    from .brief import recheck
    recheck(stories, cfg, report)                    # summaries made under older rules are checked again
    hand_apply(stories, report)
    if not only_hand:
        add_briefs(stories, cfg, report)
    for s in stories:
        fix_facts(s)                                 # 27 Dec: ASEAN has 11 members, older stories too
    stories = merge_languages(stories, cfg)
    # only stories whose AI summary passed the fact checks go on the website (Mak, 4 Dec: quality first);
    # the others stay in the editor's Telegram digest
    ok = (lambda s: True) if rc.get("publish_unchecked", False) else (lambda s: bool(s.get("checked")))
    dropped = [s for s in stories if not ok(s)]
    stories = [s for s in stories if ok(s)]
    if dropped:
        report.append(f"🚫 Not published (no checked summary): {len(dropped)}")
    stories = dedupe(stories, cfg, outlet_key, report)  # the same news twice → one story (AI decides close cases)
    new_crit = [s for s in stories if s.get("critical") and s["key"] not in known_keys]
    for s in new_crit:                               # Mak checks every single-source story (⋯ → edit / hide)
        report.insert(0, f"⚠️ SINGLE-SOURCE critical story is live — please check: {s.get('title_en') or s['title']} ({s['refs'][0]['source']})")
    for s in stories:                                # a story seen again keeps its embed choice up to date
        if s.get("media"):
            s.pop("photo", None)
    add_photos(stories, cfg)                         # no embeddable post: a free-licence photo of the place
    for s in stories:                                # outlet descriptions: a short preview for the source card only
        for r in s["refs"]:
            snip = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.pop("summary", "") or "")).strip()
            if snip and "snip" not in r and snip.lower() not in (r.get("title") or "").lower():
                r["snip"] = snip[:220].rsplit(" ", 1)[0] + "…" if len(snip) > 220 else snip
    # when it first appeared on OUR site (shown and sorted by it). A story new in this run gets THIS run's time,
    # never the outlet's article time (Mak, 5 Dec: a 22:44 catch-up story looked "14 hours old" and was missed).
    old_keys = set(old_by_key) | {k for o in old for k in o.get("merged") or []}
    for s in stories:
        was = (old_by_key.get(s["key"]) or {}).get("published")
        if not was and s["key"] in old_keys:
            was = next((o.get("published") for o in old if s["key"] in (o.get("merged") or [])), None)
        s["published"] = was or (s.get("published") if s["key"] in old_keys else None) or data["updated"]
    for s in stories:                                # reprints / weak sources: shown, labelled «បោះផ្សាយឡើងវិញ», not counted
        for r in s["refs"]:
            if is_weak(r["source"], r["link"], cfg):
                r["weak"] = True
            else:
                r.pop("weak", None)
    site = {"updated": data["updated"], "stories": stories,
            "new": sum(1 for s in stories if s["published"] == data["updated"])}
    write_json(path, site)
    write_site_parts(site, path.parent, int(rc.get("site_first", 40)))
    return {**site, "report": report}


SITE_TOPICS = ("economy", "invest", "travel", "useful", "people", "sport")   # = TOP in docs/index.html (built-in topics)
SITE_DROP = ("photo_words", "photo_tried", "check_v", "bg_km", "bg_en")   # used by the radar only, never by the page


def write_site_parts(site: dict, docs: Path, first: int = 40) -> None:
    """Speed (Mak, 14 Dec: "go lighter"): radar.json grows every day (704 kB on 14 Dec) and the page read ALL of it
    before the first post, and again every minute to look for new stories. The page now reads:
    - radar-new.json: the newest `first` stories (by publish time), compact — drawn at once, checked every minute;
    - radar-old.json: all older stories — loaded quietly after the first posts are on screen, or at once when a
      reader needs them (end of the feed, search, a topic, Saved, the radar tab, a link to an old story).
    radar.json stays complete for the post server, share cards and reports."""
    st = sorted(site.get("stories") or [], key=lambda o: o.get("published") or o.get("first") or o.get("latest") or "", reverse=True)
    slim = [{k: v for k, v in o.items() if k not in SITE_DROP} for o in st]
    head = {k: v for k, v in site.items() if k != "stories"}
    # 20 Dec (Mak): «ព័ត៌មានតាមប្រធានបទ» must count every story at once, not only the newest `first` → the keys of the older
    # stories by topic (the page's own rule: the first built-in topic of the story, else economy), a few kB
    older_topics: dict = {}
    for o in slim[first:]:
        k = next((t for t in (o.get("topics") or []) if t in SITE_TOPICS), "economy")
        older_topics.setdefault(k, []).append(o.get("key"))
    for name, part in (("radar-new.json", {**head, "stories": slim[:first], "older": len(slim) - first if len(slim) > first else 0,
                                           "older_topics": older_topics}),
                       ("radar-old.json", {"updated": site.get("updated"), "stories": slim[first:]})):
        tmp = docs / (name + ".tmp")
        tmp.write_text(json.dumps(part, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(docs / name)


def editor_kept(cfg: dict) -> set:
    """Keys of stories the editor corrected by hand (Mak, 9 Dec 22:49: the ADB Siem Reap road story "is considerable").
    A hand-corrected story is the editor's own decision: the outlet-count rules never take it off the site
    (the skip list, ⚠️ and the 14-day archive still apply). Empty if the post server cannot be reached."""
    import urllib.request
    api = (cfg.get("radar") or {}).get("posts_api")
    if not api:
        return set()
    try:
        req = urllib.request.Request(api.rstrip("/") + "/api/story-flags",
                                     headers={"User-Agent": "Mozilla/5.0 (khmerasian radar)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read())
        return {f["key"] for f in d.get("flags") or [] if f.get("state") == "edited"} | set((d.get("edits") or {}).keys())
    except Exception as e:  # noqa: BLE001
        log.warning("Could not read the editor's edits: %s", e)
        return set()


def flagged(cfg: dict) -> list[dict]:
    """Stories whose AI summary readers reported as wrong (from the post server); [] if it cannot be reached."""
    import urllib.request
    api = (cfg.get("radar") or {}).get("posts_api")
    if not api:
        return []
    try:
        req = urllib.request.Request(api.rstrip("/") + "/api/story-flags",
                                     headers={"User-Agent": "Mozilla/5.0 (khmerasian radar)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read()).get("flags") or []
    except Exception as e:  # noqa: BLE001
        log.warning("Could not read reader reports: %s", e)
        return []


def check_report(site: dict, cfg: dict) -> str:
    """The editor's check report: what the AI summaries did this run, and what readers reported."""
    lines = site.get("report") or []
    titles = {s["key"]: (s.get("title_en") or s.get("title") or "")[:70] for s in site.get("stories") or []}
    flags = [f for f in flagged(cfg) if f.get("state") in ("hidden", "removed") or f.get("reports")]
    out = []
    if lines:
        ok = sum(1 for x in lines if x.startswith("✅"))
        out += [f"🤖 AI summaries this run: {ok} published after the checks, {len(lines) - ok} kept headline-only", *lines]
    if flags:
        out += ["", "⚑ Reported by readers (hidden summaries wait for you in Review):"]
        out += [f"- {titles.get(f['key'], f['key'])}: {f.get('reports', 0)} report(s), {f.get('state') or 'shown'}" for f in flags]
    return "\n".join(out)


def run_hand(cfg: dict, send: bool = True) -> dict:
    """Publish the summaries Claude wrote (Mak, 1 Jan 2027): the headlines of the last radar run, no new search, no AI writing."""
    from .brief import set_free
    from .telegram import send_message
    set_free(cfg.get("brief") or {})                 # the small jobs (photo choice, repeats) on the free light model
    data = {**read_json(RADAR, {}), "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    site = publish(data, cfg, only_hand=True)
    text = f"🆕 {site.get('new', 0)} stories written by Claude are going onto taprom.com now. Please read them when you can (⋯ → ✏️ to correct).\n\n" + (check_report(site, cfg) or "")
    log.info("\n%s", text)
    if send:
        send_message(text)
    return site


def run(cfg: dict, send: bool = True) -> dict:
    from .collect import collect
    from .telegram import send_message
    from .brief import set_free
    set_free(cfg.get("brief") or {})            # before the first AI call of the run (1 Jan)
    prev = read_json(RADAR, {})
    items = collect(cfg)
    # every headline of this run, so grouping quality can be checked and tuned on real data
    write_json(DATA / "headlines.json", [{k: it.get(k) for k in ("title", "source", "link", "lang", "origin", "published")}
                                         for it in items])
    data = rank(cfg, items, prev)
    write_json(RADAR, data)
    site = publish(data, cfg)
    save_md(data, cfg)
    text = message(data, cfg)
    from .brief import blocked_line
    n_new = site.get("new", 0)                       # Mak, 5 Dec: say plainly what this run put live
    text = (f"🆕 {n_new} new stories are live on the website now (marked 🆕, first in ថ្មីបំផុត)\n\n" if n_new
            else "ℹ️ No new stories this run\n\n" if blocked_line() else "ℹ️ No new stories this run: Google's free AI had no answers left (it starts again at 15:00)\n\n" if any(x.startswith("🆓") for x in site.get("report") or []) else "ℹ️ No new stories this run: nothing new passed the rules (2+ outlets, not a repeat)\n\n") + text
    text = blocked_line() + text                     # 1 Jan 2027: no credit at Google = the first thing Mak reads
    rep = check_report(site, cfg)
    if rep:
        text += "\n\n" + rep
    from .brief import USAGE, cost, daily_budget, flex_line, free_line, save_usage
    new = sum(1 for x in site.get("report") or [] if x.startswith("✅"))
    t = save_usage(cfg, new, site.get("report"))
    text += (f"\n\n💰 Gemini this run: {USAGE['calls']} calls, {USAGE['in']:,} in / {USAGE['out']:,} out tokens ≈ ${cost(cfg):.3f}"
             f"\n   Today ({t['day']}): {t['calls']} calls ≈ ${t['usd']:.2f} · {t['stories']} summaries published · "
             f"budget now ${daily_budget(cfg):.2f}"
             + ("\n   By job: " + " · ".join(f"{k} {v['calls']} calls ${cost(cfg, v):.3f}" for k, v in USAGE["tasks"].items()) if USAGE["tasks"] else "")
             + (free_line() or flex_line()))
    log.info("\n%s", text)
    if send:
        send_message(text)
    return data
