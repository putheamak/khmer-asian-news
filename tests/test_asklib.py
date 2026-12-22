"""22 Dec (Mak): «សួរតាព្រហ្ម» library — official pages → readable pieces; a page that fails keeps last week's copy."""
import json

from khmerasian import asklib

PAGE = """<html><head><title>Immigration</title><script>var x=1;</script><style>p{}</style></head><body>
<nav>Home | About</nav><h1>Visa extension</h1><p>Step one: bring your passport to the office.</p>
<p>Step two: fill in the form and pay the fee shown at the counter.</p><footer>© 2026</footer></body></html>"""


def test_page_text_keeps_words_not_code():
    title, text = asklib.page_text(PAGE)
    assert title == "Immigration"
    assert "Step one" in text and "var x" not in text and "Home | About" not in text and "© 2026" not in text


def test_run_writes_library_and_keeps_old_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(asklib, "OUT", tmp_path / "lib.json")
    cfg = {"ask": {"sources": [{"name": "GDI", "url": "https://a.gov.kh/", "lang": "km"}],
                   "notes": [{"title": "Checked by Mak", "text": "The office opens on weekdays.", "lang": "en", "checked": "2026-12-22"}]}}
    out = asklib.run(cfg, get=lambda u: PAGE * 3)
    assert out["docs"][0]["chunks"] and out["docs"][0]["kind"] == "official"
    assert out["docs"][1]["kind"] == "note" and out["docs"][1]["checked"] == "2026-12-22"
    def down(u):
        raise OSError("site down")
    out2 = asklib.run(cfg, get=down)                       # next week the site is down: last week's text stays
    assert out2["docs"][0]["chunks"] == out["docs"][0]["chunks"]
    assert json.loads((tmp_path / "lib.json").read_text())["docs"]
