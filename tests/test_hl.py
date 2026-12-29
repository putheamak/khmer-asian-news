"""28 Dec 2026 22:43 (Mak: "the mobile app is broken"): the pages carry the search highlighter inside themselves. As a separate file, one failed
download left the whole app blank. docs/hl.js is the master copy: after a change, copy it into the three pages."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_the_highlighter_is_inside_each_page_and_the_same():
    js = (DOCS / "hl.js").read_text(encoding="utf-8").strip()
    for f in ("index.html", "deals/index.html", "publications/index.html", "opportunities/index.html"):
        s = (DOCS / f).read_text(encoding="utf-8")
        assert re.search(r"/\*HL-START.*?\*/\n(.*)\n/\*HL-END\*/", s, re.S).group(1) == js, f


def test_the_app_page_needs_no_other_script_file_to_start():
    s = (DOCS / "index.html").read_text(encoding="utf-8")
    own = [x for x in re.findall(r'<script src="([^"$]+)"', s) if not x.startswith("http") and not x.startswith(("orders.js", "install.js"))]      # these two are extras: the app was tested to open without them (28 Dec)
    assert own == []
