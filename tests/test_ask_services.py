"""26 Dec 22:43: the 262 services of the khan, city and district halls (Prakas 343, 28 April 2026)."""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools")); import owso


def test_all_262_once_and_45_free():
    r = owso.rows()
    assert [x["no"] for x in r] == list(range(1, 263))
    assert sum(1 for x in r if str(x["fee"]).lower() in ("0", "free", "none")) == 45
    assert all(x["km"] and x["en"] and str(x["days"]) for x in r)


def test_json_is_up_to_date():
    f = ROOT / "docs/ask-services.json"; before = f.read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "tools/build_services.py")], check=True, cwd=ROOT, capture_output=True)
    after = f.read_text(encoding="utf-8"); f.write_text(before, encoding="utf-8")
    assert json.loads(before) == json.loads(after)
    d = json.loads(before); assert d["total"] == 262 and d["free"] == 45 and sum(s["count"] for s in d["sectors"]) == 262
