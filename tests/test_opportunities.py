"""29 Dec (Mak): «ឱកាស / Opportunities» — every entry is complete, says how it was checked, and closes by itself."""
import json
import re
from datetime import datetime
from pathlib import Path

D = json.loads(Path("docs/opportunities.json").read_text(encoding="utf-8"))
KM = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
nums = lambda s: sorted(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d)", "", s.translate(KM))))


def test_every_entry_is_complete():
    ids = [p["id"] for p in D["items"]]
    assert len(ids) == len(set(ids))
    for p in D["items"]:
        assert re.fullmatch(r"opp-[a-z0-9-]{3,56}", p["id"]) and p["tab"] in ("fund", "study"), p["id"]
        assert p["url"].startswith("https://") and p["seen"] in ("page", "listing") and p["org"] and p["title"], p["id"]
        assert all(p[k + l] for k in ("amount", "who", "sum") for l in ("_km", "_en")) and re.search("[\u1780-\u17ff]", p["title_km"]), p["id"]
        assert 3 <= p["sum_km"].count("។") <= 5 and 3 <= len(re.findall(r"[.?](?=\s|$)", p["sum_en"].replace("U.S.", "US"))) <= 5, p["id"]


def test_a_call_has_a_closing_time_or_says_why_not():
    for p in D["items"]:
        assert sum(bool(p.get(k)) for k in ("closes", "always", "ask", "soon")) == 1, p["id"]
        if p.get("closes"):
            c = datetime.fromisoformat(p["closes"])
            assert c.tzinfo and 0 <= (c.date() - datetime.fromisoformat(p["deadline"]).date()).days <= 1, p["id"]


def test_the_same_figures_in_both_languages():
    for p in D["items"]:
        for k in ("amount", "who", "sum"):
            assert nums(p[k + "_km"]) == nums(p[k + "_en"]), (p["id"], k)


def test_no_jobs_abroad_and_the_page_is_private():
    assert all(l["url"].startswith("https://") for l in D["jobs"]["links"])
    s = Path("docs/opportunities/index.html").read_text(encoding="utf-8")
    assert "noindex" in s and "if(!me.editor)return" in s
