"""No repeated stories (Mak, 4 Dec 2026): "keep moving to the next new topic, not a repetitive one".

1. Every run, each story is compared with the stories of the last few days (both languages, using the outlets'
   headlines and the AI's English headline). Pairs that share enough distinctive words are candidates.
2. A candidate pair that is nearly identical is merged at once. The others go to Gemini in ONE call: "is B the
   same news event as A, or only a repeat of it?" Different events on related subjects stay separate.
3. A repeat is merged INTO the earlier story: its outlets are added (the outlet count grows), the earlier story
   keeps its place, summary, photo and comments, and is marked "updated". No second post appears.
Decisions are remembered (data/dedupe_cache.json) so the same pair is not asked twice.

Region quota per run (Mak, 4 Dec 2026): Cambodia 40%, Asia incl. Southeast Asia 40%, Western/other 20%.
"""
from __future__ import annotations

import json
import math
import os
from collections import Counter
from datetime import datetime, timedelta

from .common import DATA, log, read_json, write_json
from .text import hits, tokens

CACHE = DATA / "dedupe_cache.json"

PROMPT = """You are the editor of a news site whose rule is: never repeat a topic, always move on to new news.
For each numbered pair of stories, decide whether B REPEATS A. B repeats A when it is about the same news subject:
the same event, speech, announcement, decision, ceremony or report, OR reactions to it (congratulations, messages,
celebrations, praise, commentary) - even if the wording, the outlets or the language (Khmer / English) differ.
B does NOT repeat A when it reports a genuinely NEW development: a new decision, new figures, a new event or a
different subject (for example a different UNESCO listing, or the same person speaking about another matter).

Return JSON: {{"same": [numbers of the pairs where B repeats A]}}

{pairs}
"""


def _texts(s: dict) -> list[str]:
    return [t for t in [s.get("title_en"), s.get("title_km"), s.get("title")] + [r.get("title") for r in s.get("refs") or []] if t]


def _label(s: dict) -> str:
    t = s.get("title_en") or s.get("title") or ""
    heads = "; ".join((r.get("title") or "")[:110] for r in (s.get("refs") or [])[:3])
    return f"{t} (outlets: {heads})"


def region(s: dict, cfg: dict) -> str:
    """cambodia / asia / western, for the quota."""
    rc = cfg.get("regions") or {}
    countries = set(s.get("countries") or [])
    text = " ".join(_texts(s))
    if not countries and hits(rc.get("world_words") or [], text):   # Khmer or Cambodian outlet, but news from far away (29 Dec: Sudan)
        return "western"
    if "cambodia" in countries or (s.get("lang") == "km" and not countries - {"cambodia"}):
        return "cambodia"
    sea_words = [w for k, v in (cfg.get("countries") or {}).items() if k != "cambodia" and isinstance(v, dict)
                 for w in (v.get("en") or []) + (v.get("km") or [])]
    if countries or hits(rc.get("asia_words") or [], text) or hits(sea_words, text):   # any headline naming Asia
        return "asia"
    if cambodian_refs(s, cfg) * 2 >= len(s.get("refs") or []) > 0:   # no country named, mostly Cambodian outlets (9 Dec)
        return "cambodia"
    return "western"


def cambodian_refs(s: dict, cfg: dict) -> int:
    """How many of a story's headlines come from the Cambodian outlets listed in `regions: cambodian_outlets`."""
    owners = cfg.get("owners") or {}
    names = [n.lower() for g in (cfg.get("regions") or {}).get("cambodian_outlets") or [] for n in owners.get(g, [])]
    n = 0
    for r in s.get("refs") or []:
        src = (r.get("source") or "").lower()
        link = (r.get("link") or "").lower()
        host = link.split("/")[2] if "//" in link else ""
        if any(x in src or (host and x in host) for x in names):
            n += 1
    return n


def per_run(rc: dict) -> int:
    """New stories this run: `new_per_run`, or `new_per_run_evening` for the evening run (17:00–23:59 Cambodia, Mak 7 Dec)."""
    import datetime as _d
    h = (_d.datetime.now(_d.timezone.utc) + _d.timedelta(hours=7)).hour
    if 17 <= h and "new_per_run_evening" in rc:
        return rc["new_per_run_evening"]
    return rc.get("new_per_run", 10)


def pick_by_quota(cands: list[dict], cfg: dict) -> list[dict]:
    """Choose this run's NEW talking points: Cambodia 40%, Asia 40%, Western 20% of `radar: new_per_run`.
    Candidates come best-first; a region without enough stories leaves its places to the others (Cambodia and
    Asia first; Western never gets more than its share)."""
    rc = cfg.get("radar") or {}
    n = per_run(rc)
    share = (cfg.get("regions") or {}).get("quota") or {"cambodia": 0.4, "asia": 0.4, "western": 0.2}
    want = {r: round(n * q) for r, q in share.items()}
    by = {r: [c for c in cands if c["region"] == r] for r in share}
    chosen = []
    for r in share:
        chosen += by[r][: want[r]]
    left = n - len(chosen)
    for r in ("cambodia", "asia"):                 # spare places: more Cambodian, then more Asian news
        ids = {id(c) for c in chosen}
        extra = [c for c in by.get(r, []) if id(c) not in ids][: max(0, left)]
        chosen += extra
        left -= len(extra)
    order = {id(c): i for i, c in enumerate(cands)}
    return sorted(chosen, key=lambda c: order[id(c)])


def _ask(pairs: list[tuple[dict, dict]], cfg: dict) -> set[int] | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not pairs:
        return None
    from .brief import _post
    bc = cfg.get("brief") or {}
    text = "\n".join(f"{i + 1}. A: {_label(a)}\n   B: {_label(b)}" for i, (a, b) in enumerate(pairs))
    for model in [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-3.8-flash"])):
        try:
            out = _post(model, key, PROMPT.format(pairs=text), task="repeats", light=True)
            return {int(x) - 1 for x in out.get("same") or [] if str(x).isdigit() and 0 < int(x) <= len(pairs)}
        except Exception as e:  # noqa: BLE001
            log.warning("Duplicate check failed (%s): %s", model, e)
    return None


def _merge_into(keep: dict, dup: dict, outlet_key, cfg: dict) -> None:
    have = {outlet_key(r["source"], r["link"], cfg) for r in keep["refs"]}
    keep["refs"] += [r for r in dup["refs"] if outlet_key(r["source"], r["link"], cfg) not in have]
    keep["refs"] = keep["refs"][:8]
    keep["outlets"] = len(keep["refs"])
    keep["latest"] = max(keep.get("latest") or "", dup.get("latest") or "")
    keep["first"] = min(keep.get("first") or keep["latest"], dup.get("first") or dup.get("latest") or keep["latest"])
    if not keep.get("media") and dup.get("media"):
        keep["media"] = dup["media"]
        keep.pop("photo", None)
    if not keep.get("brief_km") and dup.get("brief_km"):
        for k in ("title_km", "title_en", "brief_km", "brief_en", "ai", "checked"):
            if k in dup:
                keep[k] = dup[k]
    keep["merged"] = sorted(set(keep.get("merged") or []) | {dup["key"]} | set(dup.get("merged") or []))
    if dup.get("latest", "") > (keep.get("first") or ""):
        keep["updated"] = dup.get("latest")


def dedupe(stories: list[dict], cfg: dict, outlet_key, report: list | None = None) -> list[dict]:
    """Merge repeated stories into the earliest one. Returns the stories that remain."""
    dc = cfg.get("dedupe") or {}
    if dc.get("enabled", True) is False or len(stories) < 2:
        return stories
    days = dc.get("window_days", 4)
    low, high = dc.get("ask_above", 0.2), dc.get("merge_above", 0.75)
    titles = [t for s in stories for t in _texts(s)]
    df = Counter(w for t in titles for w in tokens(t))
    n = max(200, len(titles))
    idf = lambda w: math.log((n + 1) / (df[w] + 0.5))  # noqa: E731
    toks = {s["key"]: frozenset(w for t in _texts(s) for w in tokens(t)) for s in stories}

    def sim(a: dict, b: dict) -> float:
        ta, tb = toks[a["key"]], toks[b["key"]]
        sh = ta & tb
        if not sh:
            return 0.0
        return sum(idf(w) for w in sh) / max(1e-9, min(sum(idf(w) for w in ta), sum(idf(w) for w in tb)))

    sea = set((cfg.get("countries") or {}).keys()) - {"cambodia"}
    order = sorted(stories, key=lambda s: s.get("first") or s.get("latest") or "")
    cache = read_json(CACHE, {})
    strong, ask = [], []
    for j, b in enumerate(order):
        tb = b.get("first") or b.get("latest") or ""
        for a in order[:j]:
            ta = a.get("latest") or ""
            try:
                if (datetime.fromisoformat(tb) - datetime.fromisoformat(ta)) > timedelta(days=days):
                    continue
            except ValueError:
                pass
            ca, cb = set(a.get("countries") or []) & sea, set(b.get("countries") or []) & sea
            if ca and cb and not ca & cb:            # Laos inflation is not Indonesia inflation
                continue
            x = sim(a, b)
            if x < low:
                continue
            ck = "v2|" + "|".join(sorted([a["key"], b["key"]]))
            if ck in cache:
                if cache[ck]:
                    strong.append((a, b))
                continue
            (strong if x >= high else ask).append((a, b))
    ask = sorted(ask, key=lambda p: -sim(*p))[: dc.get("max_ask", 40)]
    same = _ask(ask, cfg)
    if same is not None:
        for i, (a, b) in enumerate(ask):
            ck = "v2|" + "|".join(sorted([a["key"], b["key"]]))
            cache[ck] = i in same
            if i in same:
                strong.append((a, b))
    gone: dict[str, str] = {}

    def root(k: str) -> str:
        while k in gone:
            k = gone[k]
        return k

    by_key = {s["key"]: s for s in stories}
    direct = {frozenset((a["key"], b["key"])) for a, b in strong}
    for a, b in sorted(strong, key=lambda p: (p[0].get("first") or "", p[1].get("first") or "")):
        ka, kb = root(a["key"]), root(b["key"])
        if ka == kb:
            continue
        # no chains: A≈B and B≈C does not make A≈C. A story joins another only if the two were judged the same
        if frozenset((ka, kb)) not in direct:
            continue
        keep, dup = sorted([by_key[ka], by_key[kb]], key=lambda s: s.get("first") or s.get("latest") or "")
        _merge_into(keep, dup, outlet_key, cfg)
        gone[dup["key"]] = keep["key"]
        if report is not None:
            report.append(f"🔁 Repeat merged: «{(dup.get('title_en') or dup['title'])[:60]}» → «{(keep.get('title_en') or keep['title'])[:60]}»")
    write_json(CACHE, {k: v for k, v in list(cache.items())[-3000:]})
    if gone:
        log.info("Repeated stories merged: %d", len(gone))
    return [s for s in stories if s["key"] not in gone]


EDITOR = """You are the editor of Khmer-Asian News, a Khmer-language news site for Cambodian readers.
From the numbered headlines below (each from one major regional news outlet), choose up to {k} stories that are
the most important and useful for Cambodian readers: economy, trade, investment, prices, jobs and migrant work,
travel and tourism, technology, health, education, environment, disasters' effects on the region, ASEAN cooperation.
Never choose: party politics or elections, crime, celebrities, sport, war or military, betting, financial tips,
or a story that repeats one of the stories ALREADY PUBLISHED. Prefer different subjects and different countries.
Return JSON: {{"pick": [numbers, best first]}}

ALREADY PUBLISHED:
{done}

HEADLINES:
{items}
"""


def fill_from_singles(chosen: list[dict], singles: list[dict], old: list[dict], known_links: set, cfg: dict) -> list[dict]:
    """Fill the Asia / Western places of this run that 3-outlet stories could not fill."""
    rc = cfg.get("radar") or {}
    share = (cfg.get("regions") or {}).get("quota") or {"cambodia": 0.4, "asia": 0.4, "western": 0.2}
    n = per_run(rc)
    have = {r: sum(1 for c in chosen if not c.get("_known") and c.get("region") == r) for r in share}
    need = {r: max(0, round(n * share[r]) - have[r]) for r in ("asia", "western") if r in share}
    if not sum(need.values()) or not singles or rc.get("singles", True) is False:
        return []
    pool = []
    for sg in singles:
        if any(r["link"] in known_links for r in sg["refs"]):
            continue
        sg = {**sg, "lang": "en", "_rank": 99, "_known": False}
        sg["region"] = region(sg, cfg)
        if need.get(sg["region"], 0) > 0:
            pool.append(sg)
    if not pool:
        return []
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return []
    from .brief import _post
    bc = cfg.get("brief") or {}
    done = "\n".join(f"- {o.get('title_en') or o.get('title')}" for o in old[:60]) or "(none)"
    items = "\n".join(f"{i + 1}. [{sg['region']}] {sg['refs'][0]['source']}: {sg['title']}" for i, sg in enumerate(pool[:60]))
    picks = None
    for model in [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-3.8-flash"])):
        try:
            out = _post(model, key, EDITOR.format(k=sum(need.values()) * 2, done=done, items=items), task="editor", light=True)
            picks = [int(x) - 1 for x in out.get("pick") or [] if str(x).isdigit() and 0 < int(x) <= len(pool[:60])]
            break
        except Exception as e:  # noqa: BLE001
            log.warning("Editor pick failed (%s): %s", model, e)
    out = []
    for i in picks or []:
        sg = pool[i]
        if need.get(sg["region"], 0) > 0:
            need[sg["region"]] -= 1
            out.append(sg)
    log.info("One-outlet stories picked for Asia/Western: %d", len(out))
    return out
