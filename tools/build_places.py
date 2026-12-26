"""docs/ask-places.json: provinces, districts, communes (NCDD gazetteer, MIT package @sothikhorn/cambodia-gazetteer 2.2.0) + area/population + offices.
usage: python3 tools/build_places.py <folder package/data of the npm package> <log with the PROBE wf lines>"""
import json, re, sys, yaml
src, log = sys.argv[1:3]
L = lambda n: json.load(open(f"{src}/{n}.json"))
num = lambda s: (re.search(r"\d[\d,]*(?:\.\d+)?", s) or [""])[0].replace(",", "")
clean = lambda s: re.sub(r"[​‌‍]", "", s).strip()
wf = {}
for ln in open(log, errors="replace"):
    m = re.search(r"PROBE wf (\[.*\])\s*$", ln)
    if m:
        a = json.loads(m[1]); wf[a[0]] = {"area": num(a[2]), "pop": num(a[3]), "year": (re.search(r"20\d\d", a[4]) or [""])[0], "url": "https://en.wikipedia.org/wiki/" + a[1].replace(" ", "_")}
KH = {"1201": "Chamkar Mon", "1202": "Daun Penh", "1203": "Prampir Makara", "1204": "Tuol Kouk", "1205": "Dangkao", "1206": "Mean Chey", "1207": "Russey Keo", "1208": "Sen Sok", "1209": "Pou Senchey", "1210": "Chroy Changvar", "1211": "Prek Pnov", "1212": "Chbar Ampov", "1213": "Boeng Keng Kang", "1214": "Kamboul"}
PR = {"Siemreap": "Siem Reap", "Kratie": "Kratié", "Takeo": "Takéo", "Mondul Kiri": "Mondulkiri", "Ratanak Kiri": "Ratanakiri", "Ratanakkiri": "Ratanakiri"}
P, D = [], []
for p in L("provinces"):
    en = PR.get(p["en_name"], p["en_name"]); w = wf.get(en + " province") or wf.get(en) or {}
    if not w.get("area"): print("no figures:", p)
    P.append({"c": p["code"], "km": clean(p["name"]), "en": en, **{k: v for k, v in w.items() if v}})
for d in L("districts"):
    w = wf.get("Khan " + KH.get(d["code"], "?"), {}); w = w if w.get("area") else {}
    D.append({"c": d["code"], "km": clean(d["name"]), "en": KH.get(d["code"], d["en_name"]), **{k: v for k, v in w.items() if v}})
C = [[c["code"], clean(c["name"]), c["en_name"]] for c in L("communes")]
o = yaml.safe_load(open("ask_offices.yaml"))
out = {"checked": o["checked"], "source": "https://data.opendevelopmentmekong.net/dataset/cambodia-gazetteer", "data_date": "2024-10-14", "P": P, "D": D, "C": C,
       "offices": [dict(zip(["rx", "km", "en", "name_km", "name_en", "since", "url"], x + ([o["url"]] if len(x) == 6 else []))) for x in o["offices"]]}
json.dump(out, open("docs/ask-places.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(P), len(D), len(C), len(out["offices"]), [x["en"] for x in P if not x.get("area")], [x["en"] for x in D if x["c"].startswith("12") and not x.get("area")])
