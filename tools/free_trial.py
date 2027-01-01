"""Which free model writes today's news well enough? Reads only: publishes and saves nothing. (1 Jan 2027)
Every writer gets the same real stories, the same prompt and the same checks (code check + AI check by another model)."""
import os, sys, time
sys.path.insert(0, ".")
from khmerasian import brief as B
from khmerasian.common import DATA, load_config, read_json
import json
cfg = load_config(); bc = cfg["brief"]; key = os.environ["GEMINI_API_KEY"]
B.set_thinking(bc); B.set_free(bc); B.FREE["until"] = 9e18
W, C = os.environ["WRITERS"].split(), os.environ["CHECKERS"].split()
names = cfg.get("names") or []
nb = B.names_block(names) + B.terms_block(cfg.get("terms") or []) + B.facts_block(cfg.get("facts") or [])
countries = [w for v in (cfg.get("countries") or {}).values() if isinstance(v, dict) for ph in (v.get("en") or []) + [v.get("label", "")] for w in str(ph).split()]
S = [s for s in json.load(open("docs/radar.json"))["stories"] if len(s.get("refs") or []) >= 2][: int(os.environ.get("N") or 6)]
print("STORIES", len(S), "writers", W, "checkers", C)
for n, s in enumerate(S, 1):
    items = "\n".join(f"- {r['source']}: {r['title']}" + (f" | {r['snip']}" if r.get("snip") else "") for r in s["refs"])
    print(f"SRC {n} " + items.replace("\n", " // ")[:1100])
    for w in W:
        fix = ""
        for t_ in (1, 2):
            t = time.time()
            try:
                out = B._post(w, key, B.PROMPT.format(n=len(s["refs"]), items=items, names=nb, fix=fix), level="medium")
                tw = time.time() - t
                out = {k: str(out.get(k) or "").strip() for k in ("title_km", "title_en", "brief_km", "brief_en", "background_km", "background_en")}
                B.fix_facts(out)
                probs, who = B.code_check(out, s["refs"], names, countries), "-"
                for c in C:
                    if c == w: continue
                    try:
                        r = B._post(c, key, B.CHECK.format(items=items, summary="\n".join(f"{k}: {v}" for k, v in out.items() if v), names=nb), task="check", level="medium")
                        probs += [str(p) for p in r.get("problems") or []] or ([] if r.get("ok") is True else ["not confirmed"]); who = c; break
                    except Exception as e:  # noqa: BLE001
                        print("  checker", c, repr(e)[:90])
                print(f"OUT {n} {w} try{t_} {tw:.0f}s check by {who}: {'PASS' if not probs and who != '-' else 'FAIL ' + ' | '.join(probs)[:500]}")
                print(f"KM {n} {out['title_km']} ▪ {out['brief_km']} ▪ BG {out['background_km']}"); print(f"EN {n} {out['title_en']} ▪ {out['brief_en']}")
                if not probs: break
                fix = "\nYour first version is below, with the fact checker's problems. EDIT it: keep every sentence that was right, change only what the problems name, and leave a detail out if the sources do not support it. Do not add anything new.\nProblems:\n" + "\n".join("- " + p for p in probs[:8]) + "\nFirst version:\n" + "\n".join(f"{k}: {v}" for k, v in out.items() if v) + "\n"
            except Exception as e:  # noqa: BLE001
                print(f"OUT {n} {w} try{t_} ERROR {e!r}"[:200]); break
