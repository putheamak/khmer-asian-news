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


def test_the_page_gives_the_same_numbers():
    n = len(json.loads((ROOT / "docs/ask-places.json").read_text(encoding="utf-8"))["G"]); g = (ROOT / "guides.yaml").read_text(encoding="utf-8")
    assert f"names of {n} governors" in g
