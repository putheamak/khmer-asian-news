"""radar-new.json (newest first, compact) + radar-old.json (the rest) together hold every story once (14 Dec)."""
import json
from khmerasian.radar import write_site_parts, SITE_DROP


def test_parts(tmp_path):
    st = [{"key": f"k{i}", "published": f"2026-12-{10 + i % 5:02d}T0{i % 10}:00", "photo_words": "x", "refs": []} for i in range(50)]
    write_site_parts({"updated": "u", "new": 0, "stories": st}, tmp_path, 40)
    new = json.loads((tmp_path / "radar-new.json").read_text(encoding="utf-8"))
    old = json.loads((tmp_path / "radar-old.json").read_text(encoding="utf-8"))
    assert len(new["stories"]) == 40 and len(old["stories"]) == 10 and new["older"] == 10 and new["updated"] == "u"
    keys = [s["key"] for s in new["stories"] + old["stories"]]
    assert sorted(keys) == sorted(s["key"] for s in st)
    pub = [s["published"] for s in new["stories"] + old["stories"]]
    assert pub == sorted(pub, reverse=True)
    assert not any(k in s for s in new["stories"] for k in SITE_DROP)
    assert "\n" not in (tmp_path / "radar-new.json").read_text(encoding="utf-8")
