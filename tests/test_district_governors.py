"""26 Dec 23:33: governors of cities, districts and khans: dated, linked, in the right place."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))


def test_places_json_is_built_from_the_yaml(monkeypatch):
    import build_district_governors as b
    monkeypatch.chdir(ROOT); p = json.loads((ROOT / "docs/ask-places.json").read_text(encoding="utf-8")); q = b.add(json.loads(json.dumps(p)))
    assert p["G"] == q["G"] and p["K"] == q["K"] and p["pins"] == q["pins"] and len(p["K"]) == 33 and len(p["G"]) >= 129
    for c, (name, sex, seen, url) in p["G"].items():
        assert re.fullmatch(r"[\u1780-\u17dd]+( [\u1780-\u17dd]+)+", name), name
        assert sex in "MF" and re.fullmatch(r"2026-\d\d-\d\d", seen) and "រង" not in name.split(), c
    assert sum(c.startswith("12") and len(c) == 4 for c in p["G"]) == 14


def test_no_page_of_its_own_and_mak_confirmed_names():
    """27 Dec 13:59 (Mak): the list lives in Ask only; four spellings are his."""
    assert "district-governors" not in (ROOT / "guides.yaml").read_text(encoding="utf-8") and not (ROOT / "docs/guide/district-governors").exists()
    g = json.loads((ROOT / "docs/ask-places.json").read_text(encoding="utf-8"))["G"]
    assert [g[c][0] for c in ("1201", "1506", "810", "1715")] == ["កៀង ល័ក្ស", "ធាង ឡេង", "ជឺ សុងហៃ", "អ៊ឹង សោភ័ណ"]
