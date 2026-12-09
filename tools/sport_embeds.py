"""Sport stories (docs/sport.json): turn a Facebook "share" link in `embed:` (facebook.com/share/p/…, fb.me/…) into the
post's real address, which Facebook's embed player accepts (Mak, 9 Dec). Same way as the post server: ask as a browser,
then as Facebook's link-preview reader, and take the redirect or the page's og:url. Only the address is taken.
Run: python tools/sport_embeds.py  (in the "Share cards" job, before the cards)."""
from __future__ import annotations

import html
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILE = ROOT / "docs" / "sport.json"
SHARE = re.compile(r"^https?://(www\.|m\.|web\.)?facebook\.com/share/|^https?://fb\.me/")
REAL = re.compile(r"^https://(www\.|m\.)?facebook\.com/(?!share/|login|checkpoint|sharer)[^?#]+")
UAS = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
       "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"]


def resolve(link: str) -> str | None:
    for ua in UAS:
        try:
            req = urllib.request.Request(link, headers={"User-Agent": ua, "Accept-Language": "en"})
            with urllib.request.urlopen(req, timeout=20) as r:
                final, page = r.geturl(), r.read(400_000).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print("not resolved with", ua[:20], e)
            continue
        if REAL.match(final):
            return REAL.match(final).group(0)
        m = re.search(r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)', page)
        if m and REAL.match(html.unescape(m.group(1))):
            return REAL.match(html.unescape(m.group(1))).group(0)
    return None


def main() -> int:
    d = json.loads(FILE.read_text(encoding="utf-8"))
    changed = False
    for s in d.get("stories") or []:
        e = s.get("embed") or ""
        if e and SHARE.match(e):
            real = resolve(e)
            print(s["key"], e, "->", real)
            if real:
                s["embed_share"], s["embed"] = e, real
                changed = True
    if changed:
        FILE.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
