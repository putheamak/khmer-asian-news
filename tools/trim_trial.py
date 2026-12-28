"""Tests the cut step (brief.trim) on real refused stories of the last days. Publishes and saves nothing.  N = how many stories, LEAST = fewest sentences."""
import json, os, subprocess, sys
sys.path.insert(0, ".")
from khmerasian import brief as B
from khmerasian.common import load_config
cfg = load_config(); cfg["brief"]["trim"] = {"enabled": True, "min_sentences": int(os.environ.get("LEAST") or 2)}; cfg["brief"]["flex"] = {"enabled": False}
F, got = json.load(open("data/ai_failed.json")), {}
def walk(d):
    if isinstance(d, dict):
        if "refs" in d and d.get("key") in F: got.setdefault(d["key"], d)
        for v in d.values(): walk(v)
    elif isinstance(d, list):
        for v in d: walk(v)
for c in subprocess.run(["git", "log", "--format=%h", "-20", "--", "data/radar.json"], capture_output=True, text=True).stdout.split():
    walk(json.loads(subprocess.run(["git", "show", f"{c}:data/radar.json"], capture_output=True, text=True).stdout))
B._load_failed, B._save_failed = (lambda: {}), (lambda d: None)
B.usage_today = lambda c: {"usd": B.cost(cfg) if B.USAGE["calls"] else 0}
st = [{k: v for k, v in s.items() if not k.startswith(("brief", "ai", "title_"))} for s in list(got.values())[:int(os.environ.get("N") or 12)]]
old = B.trim
def trim(model, key, items, out, probs, least=3):
    new = old(model, key, items, out, probs, least)
    print("TRIM PROBLEMS:", " ;; ".join(probs)[:600]); print("TRIM SOURCES:", items.replace("\n", " ")[:900])
    for k in ("title_en", "brief_en", "brief_km"): print("TRIM BEFORE", k, out[k]); print("TRIM AFTER ", k, new[k] if new else "(no usable cut)")
    return new
B.trim = trim; rep = []
n = B.add_briefs(st, cfg, rep)
print("\n".join("TRIAL " + x for x in rep))
for s in st:
    if s.get("brief_en"): print("TRIAL sentences", len(B.sentences(s["brief_en"], False)), len(B.sentences(s["brief_km"], True)), s["key"])
print("TRIAL", n, "of", len(st), "| calls", {k: v["calls"] for k, v in B.USAGE["tasks"].items()}, "| cost now $%.3f, cutting alone $%.4f" % (B.cost(cfg), B.cost(cfg, B.USAGE["tasks"].get("trim", {"in": 0, "out": 0}))))
