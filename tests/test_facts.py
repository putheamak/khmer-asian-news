"""27 Dec 2026 (Mak): ASEAN has 11 members (Timor-Leste, 26 October 2025), never 10."""
import json
from pathlib import Path

import yaml

from khmerasian.brief import facts_block, fix_facts

ROOT = Path(__file__).resolve().parent.parent


def en(t):
    s = {"brief_en": t}; fix_facts(s); return s["brief_en"]


def km(t):
    s = {"brief_km": t}; fix_facts(s); return s["brief_km"]


def test_definition_is_corrected():
    assert "comprising 11 Southeast Asian nations" in en("ASEAN is a regional organization comprising 10 Southeast Asian nations.")
    assert "comprising eleven countries" in en("ASEAN is a regional intergovernmental organization comprising ten countries in Southeast Asia.")
    assert "has 11 member states" in en("ASEAN has 10 member states.")
    assert "ចំនួន ១១ នៅ" in km("អាស៊ាន គឺជាអង្គការតំបន់ដែលមានប្រទេសសមាជិកចំនួន ១០ នៅអាស៊ីអាគ្នេយ៍។")
    assert "ចំនួន ១១ នៅ" in km("អាស៊ាន គឺជាអង្គការក្នុងតំបន់នៃប្រទេសចំនួន ១០ នៅអាស៊ីអាគ្នេយ៍។")


def test_other_tens_stay():
    for t in ("ASEAN had 10 members until 2025.", "Ministers from 10 ASEAN countries met.", "ASEAN is helping 100 countries.",
              "ASEAN is meeting the 10 other members today.", "ASEAN is a bloc. It signed deals with 10 countries.", "ASEAN is 10 years ahead."):
        assert en(t) == t
    for t in ("អាស៊ាន គឺជាអង្គការតំបន់។ កិច្ចប្រជុំមានប្រទេសចំនួន ១០ ចូលរួម។", "អាស៊ាន មានប្រទេសចំនួន ១០០ ជាដៃគូ។"):
        assert km(t) == t


def test_writer_and_checker_get_the_fact_and_site_is_clean():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    assert "11 member" in facts_block(cfg["facts"])
    for f in ("radar.json", "radar-new.json", "radar-old.json"):
        assert not [s["key"] for s in json.loads((ROOT / "docs" / f).read_text(encoding="utf-8"))["stories"] if fix_facts(dict(s))]
