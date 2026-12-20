"""Share report (7 Dec 2026): what Facebook gets for EVERY story and reader post when its link is pasted.
Writes data/share-report.md: ✅ own picture, ↪ sent to the original post (Facebook/Telegram…), ❌ only the site's general card.
Run in GitHub Actions ("Share link check", id = all): the sandbox cannot reach the post server."""
from __future__ import annotations

import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import cards  # noqa: E402

API = cards.API
UA = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect)


def look(sid: str, en: bool = False) -> tuple[str, str]:
    url = f"{API}/s/{sid}" + ("?l=en" if en else "")
    try:
        r = OPEN.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30)
        page = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (301, 302):
            return "↪", "original post: " + (e.headers.get("Location") or "")[:70]
        return "❌", f"error {e.code}"
    except Exception as e:  # noqa: BLE001
        return "❌", f"error {e}"
    img = (re.search(r'og:image" content="([^"]+)"', page) or [None, ""])[1].replace("&amp;", "&")
    title = (re.search(r'og:title" content="([^"]*)"', page) or [None, ""])[1][:60]
    if not img or "/cards/site" in img:
        return "❌", f"general card only · {title}"
    try:
        ok = urllib.request.urlopen(urllib.request.Request(img, method="HEAD", headers={"User-Agent": UA}), timeout=30).status == 200
    except Exception:  # noqa: BLE001
        ok = False
    kind = ("video frame / words card" if "/cards/u" in img else "story card" if "/cards/" in img else
            "uploaded photo" if "/m/" in img else "YouTube picture" if "ytimg" in img else "reader card" if "/c/" in img else img[:40])
    return ("✅" if ok else "❌"), f"{kind}{'' if ok else ' (picture missing)'} · {title}"


def main() -> int:
    ids: list[tuple[str, str]] = []
    radar = json.loads((cards.DOCS / "radar.json").read_text(encoding="utf-8"))
    ids += [("r" + s["key"], "radar") for s in radar.get("stories") or []]
    sport = json.loads((cards.DOCS / "sport.json").read_text(encoding="utf-8"))
    ids += [(s["key"], "Bang Sport Daily") for s in sport.get("stories") or []]
    ids += [(k, "first stories") for k in cards.builtin_stories()]
    ids += [(f"u{p['id']}", "reader post") for p in cards.reader_posts()]
    rows, bad = [], 0
    for sid, kind in ids:
        for en in ((False, True) if kind != "reader post" else (False,)):
            mark, what = look(sid, en)
            bad += mark == "❌"
            if kind == "reader post":                    # 20 Dec: no reader's words in git — only what kind of preview
                what = what.split(" · ")[0]
            rows.append(f"| {mark} | {kind} | {sid}{' (EN)' if en else ''} | {what.replace('|', '/')} |")
    out = ["# Share report", "", f"{len(rows)} links checked · {bad} not working", "",
           "| | Kind | Id | What Facebook gets |", "|---|---|---|---|"] + rows
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "share-report.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:3]))
    print("\n".join(r for r in rows if r.startswith("| ❌")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
