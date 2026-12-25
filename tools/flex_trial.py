"""Test of Google's half-price Flex mode with real stories. Reads only: publishes nothing, saves nothing.
Writes and checks the same summaries in both modes, and prints time, tokens and result."""
import json, os, sys, time
sys.path.insert(0, ".")
from khmerasian import brief as B
from khmerasian.common import load_config

cfg = load_config(); bc = cfg["brief"]; key = os.environ["GEMINI_API_KEY"]
B.set_thinking(bc)
names = cfg.get("names") or []
nb = B.names_block(names) + B.terms_block(cfg.get("terms") or [])
model = bc["model"]
stories = [s for s in json.load(open("docs/radar-new.json"))["stories"] if s.get("brief_km")][:int(os.environ.get("N") or 4)]
for mode in ("normal", "flex"):
    B.set_flex({"flex": {**(bc.get("flex") or {}), "enabled": mode == "flex"}})
    B.USAGE.clear(); B.USAGE.update({"calls": 0, "in": 0, "out": 0, "tasks": {}})
    t_all = time.time(); good = 0
    for s in stories:
        items = "\n".join(f"- {r['source']}: {r['title']}" + (f" | {r['snip']}" if r.get("snip") else "") for r in s["refs"])
        t = time.time(); before = B.USAGE.get("flex_calls", 0)
        try:
            out = B._call(model, key, B.PROMPT.format(n=len(s["refs"]), items=items, names=nb, fix=""))
            t1 = time.time() - t
            brief = {k: out[k] for k in ("title_km", "title_en", "brief_km", "brief_en")}
            t = time.time()
            probs = B.code_check(brief, s["refs"], names) + B.ai_check(model, key, items, brief, nb)
            good += not probs
            print(f"{mode:6} write {t1:5.1f}s check {time.time() - t:5.1f}s flex calls {B.USAGE.get('flex_calls', 0) - before}/2 "
                  f"{'PASS' if not probs else 'FAIL: ' + probs[0][:140]} | {brief['title_en'][:60]}")
        except Exception as e:  # noqa: BLE001
            print(f"{mode:6} ERROR {e!r}")
    u = B.USAGE
    print(f"RESULT {mode}: {good}/{len(stories)} passed first try, {time.time() - t_all:.0f}s, {u['calls']} calls "
          f"({u.get('flex_calls', 0)} flex), {u['in']} in / {u['out']} out, today ${B.cost(cfg):.4f}, "
          f"in January ${B.cost(cfg, day='2027-01-01'):.4f}")
print("Flex refused", B.FLEX["refused"], "· no answer in time", B.FLEX["timeouts"])
