"""25 Dec: the list of Cambodia Publications keeps its rules."""
import json
import re
from pathlib import Path

D = json.loads(Path("docs/publications.json").read_text(encoding="utf-8"))
OPEN = re.compile(r"^CC BY(-SA)? \d")


def test_every_entry_is_complete():
    ids = [p["id"] for p in D["items"]]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"[a-z0-9-]{3,60}", i) for i in ids)
    for p in D["items"]:
        assert re.search("[\u1780-\u17ff]", p.get("title_km", "")), p["id"]      # 25 Dec (Mak): a Khmer title in the Khmer version
        assert p["title"] and p["authors"] and p["publisher"] and p["topic"] in D["topics"], p["id"]
        assert p["level"] in ("official", "institution", "peer") and p["langs"], p["id"]
        assert re.fullmatch(r"20\d\d(-\d\d(-\d\d)?)?", p["date"]) and re.fullmatch(r"20\d\d-\d\d-\d\d", p["checked"]), p["id"]
        assert all(u.startswith("https://") for u in [p["url"], *(p.get("files") or {}).values()]), p["id"]


def test_summaries_have_3_to_5_sentences_in_both_languages():
    for p in D["items"]:
        assert 3 <= p["sum_km"].count("។") <= 5, p["id"]
        assert 3 <= len(re.findall(r"[.?](?=\s|$)", p["sum_en"])) <= 5, p["id"]


def test_an_abstract_is_copied_only_with_an_open_licence():
    for p in D["items"]:
        if p.get("abstract"):
            assert OPEN.match(p.get("licence", "")) and p["licence_url"].startswith("https://creativecommons.org/"), p["id"]
            assert p["abstract"] != p["sum_en"]


def test_same_figures_in_khmer_and_english():
    km = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
    for p in D["items"]:
        a = {x.replace(",", ".") for x in re.findall(r"\d+(?:,\d+)?(?=%)", p["sum_km"].translate(km))}
        b = set(re.findall(r"\d+(?:\.\d+)?(?=%)", p["sum_en"]))
        assert a == b, (p["id"], a ^ b)
