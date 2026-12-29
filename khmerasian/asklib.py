"""«សួរតាព្រហ្ម / Ask Taprom» library (Mak, 22 Dec 2026).

The AI desk answers ONLY from this library: official pages the editor approved (config.yaml `ask: sources`), re-read every
week, and the editor's own checked answers (`ask: notes`). Writes docs/ask-library.json — public pages' own words in
pieces, each with its name, address and the date it was read. No Gemini here.
"""
from __future__ import annotations

import html
import json
import logging
import re
import urllib.request
from datetime import datetime, timezone

from .collect import UA
from .common import ROOT

log = logging.getLogger("khmerasian.asklib")
OUT = ROOT / "docs" / "ask-library.json"
CHUNK = 900
# 23 Dec: evisa.gov.kh answered with a robot check ("I'm not a robot") and it was saved as an official page
ROBOT = re.compile(r"i'?m not a robot|authentication challenge|verify (that )?you are (a )?human|checking your browser|"
                   r"enable javascript and cookies", re.I)


def robot_page(text: str) -> bool:
    """A robot-check page instead of the real one: such pages are short, so a long page that mentions one is kept."""
    return len(text) < 600 and bool(ROBOT.search(text.replace("\u2019", "'")))


def page_text(raw: str) -> tuple[str, str]:
    """A web page → (title, readable text): scripts, styles, menus and footers out, spaces tidied."""
    title = html.unescape(re.sub(r"\s+", " ", (re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I) or [None, ""])[1])).strip()
    body = re.sub(r"<(script|style|noscript|svg|nav|footer|header|form)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    body = re.sub(r"<br\s*/?>|</(p|div|li|h[1-6]|tr|section|article)>", "\n", body, flags=re.I)
    body = html.unescape(re.sub(r"<[^>]+>", " ", body))
    lines = [re.sub(r"[ \t\u00a0]+", " ", ln).strip() for ln in body.splitlines()]
    return title, "\n".join(ln for ln in lines if len(ln) > 2)


def chunks(text: str, size: int = CHUNK) -> list[str]:
    """Pieces of about `size` characters, cut at line ends, so one answer can quote the right part."""
    out, cur = [], ""
    for ln in text.splitlines():
        if len(cur) + len(ln) > size and cur:
            out.append(cur.strip())
            cur = ""
        cur += ln + "\n"
    if cur.strip():
        out.append(cur.strip())
    return [c for c in out if len(c) > 40]


def fetch(url: str) -> str:
    """Some government sites send a cookie and redirect to themselves (evisa.gov.kh): keep cookies like a browser."""
    import http.cookiejar
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "km,en;q=0.8"})
    raw = opener.open(req, timeout=30).read()
    return raw.decode("utf-8", "replace")


def drafts(cfg_all: dict) -> list[dict]:
    """ask_answers.yaml (25 Dec): answers for critical services, written from the page in `url`; shown as "waiting for a check"."""
    name = (cfg_all.get("ask") or {}).get("answers")
    if not name:
        return []
    import yaml
    d = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return [{"checked": d["checked"], **a} for a in d["answers"]]


def run(cfg_all: dict, get=None) -> dict:
    cfg = cfg_all.get("ask") or {}
    get = get or fetch
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        old = {d["url"]: d for d in json.loads(OUT.read_text(encoding="utf-8")).get("docs", [])
               if d.get("kind") == "official" and not robot_page(" ".join(d.get("chunks") or []))}   # only real pages: our own answer with the same address must not replace one (29 Dec)
    except Exception:  # noqa: BLE001
        old = {}
    docs = []
    for s in cfg.get("sources", []):
        try:
            title, text = page_text(get(s["url"]))
            if robot_page(text):
                raise ValueError("the site answered with a robot check, not its page")
            parts = chunks(text)[: int(s.get("max_chunks", 30))]
            if not parts:
                raise ValueError("no readable text (the page may need JavaScript)")
            docs.append({"name": s.get("name") or title, "url": s["url"], "lang": s.get("lang", "en"), "kind": "official",
                         "checked": today, "chunks": parts})
            log.info("Ask library: %s — %d pieces", s["url"], len(parts))
        except Exception as e:  # noqa: BLE001
            log.warning("Ask library: %s failed (%s)%s", s["url"], e, " — keeping last week's copy" if s["url"] in old else "")
            if s["url"] in old:
                docs.append(old[s["url"]])                     # a site that is down this week keeps last week's text
    for a in drafts(cfg_all):                                   # prepared answers, not yet checked by the editor (editors only)
        for lang in ("km", "en"):
            docs.append({"name": a[lang]["title"], "url": a["url"], "lang": lang, "kind": "note" if a.get("ok") else "draft",
                         "topic": a["topic"], "level": a["level"], "checked": str(a.get("ok") or a["checked"]), "chunks": [a[lang]["text"].strip()]})
    for n in cfg.get("notes", []):                              # the editor's checked answers
        docs.append({"name": n.get("title", "តាព្រហ្ម"), "url": n.get("url", ""), "lang": n.get("lang", "km"), "kind": "note",
                     "checked": str(n.get("checked", today)), "chunks": chunks(n["text"], 1700) or [n["text"]]})
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "docs": docs}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log.info("Ask library: %d documents", len(docs))
    return out
