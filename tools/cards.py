"""Share cards (7 Dec 2026): one 1200×630 picture per story, so a link pasted on Facebook, Telegram, X…
shows a big preview with the Khmer headline (like a Facebook post card).

The cards are typography only (headline on the site's colours): no photos of others, no AI images.
Writes docs/cards/<id>.jpg for every story on the site (radar "r<key>", Bang Sport Daily "bsd-…"),
plus docs/cards/site.jpg for the home page and reader posts. Cards of stories that left the site are deleted.

Run: python tools/cards.py   (needs: pip install playwright && python -m playwright install --with-deps chromium)
"""
from __future__ import annotations

import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "cards"

TOP = {"economy": ("សេដ្ឋកិច្ច", "#0a2f9e"), "invest": ("វិនិយោគ និងពាណិជ្ជកម្ម", "#13a36b"),
       "travel": ("ទេសចរណ៍", "#0b8fb0"), "useful": ("ការងារ និងព័ត៌មានមានប្រយោជន៍", "#b4560b"),
       "people": ("មនុស្ស និងវប្បធម៌", "#d81e3c"), "sport": ("កីឡា", "#c2410c")}

LOGO = ('<svg viewBox="0 0 44 44" width="76" height="76"><circle cx="22" cy="22" r="22" fill="#fff"/>'
        '<path d="M10 31h24M13 31V21l9-8 9 8v10M18 31v-6h8v6M22 13V8" stroke="#0a2f9e" stroke-width="2.4" fill="none" '
        'stroke-linejoin="round" stroke-linecap="round"/><rect x="10" y="33" width="24" height="3" rx="1" fill="#d81e3c"/></svg>')

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@500;700&family=Moul&display=block" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;font-family:'Kantumruy Pro',sans-serif;color:#fff;
 background:BG;display:flex;flex-direction:column;padding:56px 72px 48px}
.top{display:flex;align-items:center;gap:20px}
.brand{font-family:Moul,serif;font-size:34px;line-height:1.4}
.sub{font-size:22px;opacity:.85;font-weight:500}
.mid{flex:1;display:flex;align-items:center}
h1{font-weight:700;font-size:FSpx;line-height:1.55;display:-webkit-box;-webkit-line-clamp:LINES;-webkit-box-orient:vertical;overflow:hidden;
 text-shadow:0 2px 12px rgba(0,0,0,.18)}
.bot{display:flex;align-items:center;gap:16px;font-size:24px;font-weight:500}
.pill{background:rgba(255,255,255,.95);color:PC;padding:6px 22px;border-radius:999px;font-weight:700}
.bar{margin-left:auto;opacity:.9}
</style></head><body>
<div class="top">LOGO<div><div class="brand">ខ្មែរ-អាស៊ី</div><div class="sub">Khmer-Asian News</div></div></div>
<div class="mid"><h1>TITLE</h1></div>
<div class="bot">PILL<span class="bar">ព័ត៌មានអាស៊ីអាគ្នេយ៍ តាមរយៈភ្នែកខ្មែរ</span></div>
</body></html>"""


def page(title: str, topic: str | None) -> str:
    name, colour = TOP.get(topic or "", ("", "#0a2f9e"))
    bg = ("linear-gradient(135deg,#7c2d12,#c2410c 55%,#ea580c)" if topic == "sport"
          else "linear-gradient(135deg,#0a2f9e,#1d3fb8 45%,#d81e3c)")
    n = len(title)
    fs, lines = (64, 3) if n <= 70 else (54, 4) if n <= 120 else (46, 5)
    pill = f'<span class="pill">{html.escape(name)}</span>' if name else ""
    return (PAGE.replace("BG", bg).replace("PC", colour).replace("FS", str(fs)).replace("LINES", str(lines))
            .replace("LOGO", LOGO).replace("PILL", pill).replace("TITLE", html.escape(title)))


def wanted() -> dict[str, tuple[str, str | None]]:
    """card id -> (Khmer headline, topic)"""
    out: dict[str, tuple[str, str | None]] = {}
    radar = json.loads((DOCS / "radar.json").read_text(encoding="utf-8"))
    for s in radar.get("stories") or []:
        title = s.get("title_km") or s.get("title_en") or s.get("title") or ""
        if title:
            out["r" + s["key"]] = (title, (s.get("topics") or [None])[0])
    try:
        sport = json.loads((DOCS / "sport.json").read_text(encoding="utf-8"))
        for s in sport.get("stories") or []:
            if s.get("title_km"):
                out[s["key"]] = (s["title_km"], "sport")
    except FileNotFoundError:
        pass
    out["site"] = ("ព័ត៌មានអាស៊ីអាគ្នេយ៍ ជាភាសាខ្មែរ — រឿងដែលប្រជាជនកម្ពុជាកំពុងនិយាយ ផ្ទៀងផ្ទាត់ជាមួយប្រភពច្រើន", None)
    return out


def main() -> int:
    from playwright.sync_api import sync_playwright
    OUT.mkdir(exist_ok=True)
    want = wanted()
    for f in OUT.glob("*.jpg"):                       # stories that left the site
        if f.stem not in want:
            f.unlink()
    todo = {k: v for k, v in want.items() if not (OUT / f"{k}.jpg").exists()}
    print(f"cards: {len(want)} wanted, {len(todo)} to make")
    if not todo:
        return 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for k, (title, topic) in todo.items():
            pg.set_content(page(title, topic), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(OUT / f"{k}.jpg"), type="jpeg", quality=82)
        b.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
