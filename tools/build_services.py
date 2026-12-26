"""ask_services.yaml + data/owso_services_2026.txt → docs/ask-services.json (read by server/src/askservices.js).  Run: python3 tools/build_services.py"""
import json, re, sys, yaml
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools")); import owso
cfg = yaml.safe_load((ROOT / "ask_services.yaml").read_text(encoding="utf-8")); R = {r["no"]: r for r in owso.rows()}
def nums(s):
    out = []
    for p in s.split(","): a, _, b = p.partition("-"); out += range(int(a), int(b or a) + 1)
    return out
num = lambda s: float(s.replace(",", ""))
def size(en):                                      # "Over 100 to 200 m²" → [100, 200, "(]"] : which row fits a size in m²
    if "m²" not in en: return None
    n = [num(x) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", en.replace("m²", ""))]; e = en.lower()
    if "over" in e and len(n) == 2: return [n[0], n[1], "(]"]
    if "over" in e: return [n[0], 1e9, "(]"]
    if "or more" in e: return [n[0], 1e9, "[]"]
    if "from" in e: return [n[0], n[1], "[]"]
    if "under" in e: return [0, n[0], "[)"]
    return [0, n[0], "[]"] if "up to" in e else None
def one(no, km=None, en=None):
    r = R[no]; x = {"n": no, "km": km or r["km"], "en": en or r["en"], "fee": r["fee"], "d": r["days"], "v": r["valid"], "per": r["per"], "p": r["page"], "sub": [list(r["groups"][-1])] if r["groups"] else []}
    if not km and size(r["en"]): x["m2"] = size(r["en"])
    if no in (29, 30): x["at"] = ["pp", "city"]
    if no in (31, 32): x["at"] = ["srok"]
    if no in (204, 210): x["at"] = ["pp"]
    if no in (205, 211): x["at"] = ["city", "srok"]
    return x
cards, seen = [], []
for line in cfg["cards"].splitlines():
    f = line.split("|"); nos, flags, km, en = f[0], f[1], f[-2], f[-1]; rx = "|".join(f[2:-2]); re.compile(rx); ns = nums(nos); seen += ns
    rows = [one(n) for n in ns]
    if ns[0] == 1:
        rows, got = [], []
        for c in cfg["copies"].splitlines():
            a, k, e = c.split("|"); g = nums(a); got += g; assert len({(R[n]["fee"], R[n]["days"], R[n]["valid"]) for n in g}) == 1, c
            rows.append(one(g[0], k, e) | {"sub": []})
        assert sorted(got) == ns
    subs = {tuple(x["sub"][0]) if x["sub"] else () for x in rows}
    for x in rows: x["sub"] = x["sub"][0] if len(subs) > 1 and x["sub"] else None
    cards.append({"id": ns[0], "s": R[ns[0]]["sector"][0], "rx": rx, "need": "n" in flags, "pause": "p" in flags, "km": km, "en": en, "rows": rows})
assert sorted(seen) == sorted(R), sorted(set(R) ^ set(seen))
S = []
for r in R.values():
    if not S or S[-1]["n"] != r["sector"][0]: S.append({"n": r["sector"][0], "km": r["sector"][1], "en": r["sector"][2], "count": 0, "rx": (cfg["sectors"] or {}).get(r["sector"][0], "")})
    S[-1]["count"] += 1
out = {"checked": str(cfg["checked"]), "prakas": cfg["prakas"], "pause": cfg["pause"], "total": len(R), "free": sum(r["fee"] == "0" for r in R.values()), "sectors": S, "cards": cards}
(ROOT / "docs/ask-services.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("cards", len(cards), "services", len(seen), "bytes", (ROOT / "docs/ask-services.json").stat().st_size)
