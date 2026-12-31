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


def test_a_new_call_waits_for_mak():
    """Only calls Mak opened himself carry `public`; every later entry has no such field and waits in the private box."""
    first = {"opp-unops-umci3-2027", "opp-us-cpaig-2027", "opp-viethope-lmna-2027", "opp-fid-open", "opp-us-susi-2027", "opp-us-ugrad-2027",
             "opp-jds-2027", "opp-hungary-2027", "opp-cks-fellowship-2027", "opp-australia-awards-2028"}      # 29 Dec 2026, 21:29
    first |= {"opp-riverpreneur-2027", "opp-jds-phd-2027"}      # 30 Dec 2026: Mak checked both official pages and said "publish now"
    first |= {"opp-modra-cohort3-2027", "opp-easia-agri-2027"}      # 31 Dec 2026: Mak sent screenshots of both official pages and said to post them
    assert {p["id"] for p in D["items"] if "public" in p} <= first


def test_links_and_hidden_from_google():
    assert all(l["url"].startswith("https://") for l in D["jobs"]["links"])
    s = Path("docs/opportunities/index.html").read_text(encoding="utf-8")
    assert "noindex" in s and 'ED?"/api/pubs":"/api/opps"' in s


def test_an_old_id_is_never_used_again():
    """30 Dec (Mak): a closed call is deleted, but his «publish» mark stays on its id; a new call with that id would be public without his check."""
    old = [x["id"] for x in json.loads(Path("data/opportunities_seen.json").read_text(encoding="utf-8"))["items"] if x.get("id")]
    assert len(old) == len(set(old)) and not set(old) & {p["id"] for p in D["items"]}
