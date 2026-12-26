"""docs/ask-places.json: provinces, districts, communes (NCDD gazetteer, MIT package @sothikhorn/cambodia-gazetteer 2.2.0) + area/population + offices.
usage: python3 tools/build_places.py <folder package/data of the npm package> <log with the PROBE wf lines>"""
import unicodedata, json, re, sys, yaml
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
def gov(line):                                       # 26 Dec 15:18: one line of `governors:` → the same shape as the other offices
    code, km, en, sex, seen, url = line.split("|"); khan = len(code) == 4; p = next(x for x in (D if khan else P) if x["c"] == code); kind = "ខណ្ឌ" if khan else "ខេត្ត"
    plain = "".join(c for c in unicodedata.normalize("NFD", p["en"]) if not unicodedata.combining(c)).lower().replace("preah sihanouk", "sihanouk")
    return {"rx": "|".join(sorted({p["km"], p["km"].replace("្ដ", "្ត"), p["km"].replace("្ត", "្ដ")})) + "|" + plain.replace(" ", " ?") + {"18": "|kampong som|កំពង់សោម", "1203": "|៧ មករា|7 ?makara|prampi", "1209": "|po[ru]?r? ?sen ?chey", "1207": "|russ?ey ?keo"}.get(code, ""), "khan": khan,
            "km": "អភិបាល" + kind + p["km"], "en": f"Governor of {'Khan ' if khan else ''}{p['en']}", "name_km": km, "name_en": en, "since": "", "seen": seen, "f": sex == "F", "url": url}
# police posts (Open Development Cambodia, CC BY-SA, April 2020): matched to our khans and communes by name inside the same district
nk = lambda s: re.sub(r"[\s​-‍]", "", s).replace("្ដ", "្ត").replace("ឃ្លាំង", "ឃ្លាង").replace("ចម្ការ", "ចំការ").replace("ឬស្សី", "ឫស្សី").replace("ទី១", "១").replace("ទី២", "២").replace("ទី៣", "៣").replace("ទី៤", "៤").replace("៉", "").replace("៊", "").replace("់", "")
police, miss = {}, []
for r in json.load(open("data/police_posts_2020.json"))["rows"]:
    dn = re.sub("^ក្រុង", "", r["district"]); d = [x for x in D if nk(x["km"]) in (nk(dn), nk(r["district"].replace("ប្រាំពីរមករា", "៧មករា")))]
    if not d: miss.append((r["district"], r["post"])); continue
    tel = re.sub(r"[^\d/ ]", "", r["phone"]).strip(); pos = [float(r["lat"]), float(r["long"])] if r["lat"] and r["long"] else None
    if "អធិការដ្ឋាន" in r["post"]: police.setdefault(d[0]["c"], {"tel": tel, "pos": pos}); continue
    n = nk(re.sub(r"^.*?(រដ្ឋបាល|ប៉ុស្តិ៍)", "", r["post"].replace("ប៉ុស្តិ៍នគរបាលរដ្ឋបាល", "ប៉ុស្តិ៍").replace("ប៉ុស្តិ៍រដ្ឋបាល", "ប៉ុស្តិ៍"))); n = re.sub("^(សង្កាត់|ឃុំ)", "", n)
    n = {"បឹងទំពន១": "បឹងទំពុន១", "បឹងទំពន២": "បឹងទំពុន២", "គងណយ": "គងនយ"}.get(n, n)
    kin = [x for x in C if x[0][:-2] == d[0]["c"]]
    c = [x for x in kin if nk(x[1]) == n] or [x for x in kin if len(n) > 3 and (nk(x[1]).endswith(n) or n.endswith(nk(x[1])))]
    c = c if len(c) == 1 else []
    if c: police[c[0][0]] = {"tel": tel, "pos": pos}
    else: miss.append((r["district"], r["post"]))
print("police", len(police), "not matched", len(miss), miss[:40])
halls = {str(k): v for k, v in (yaml.safe_load(open("ask_contacts.yaml")) or {}).get("halls", {}).items()}
out = {"police": police, "halls": halls, "checked": o["checked"], "source": "https://data.opendevelopmentmekong.net/dataset/cambodia-gazetteer", "data_date": "2024-10-14", "P": P, "D": D, "C": C,
       "offices": [dict(zip(["rx", "km", "en", "name_km", "name_en", "since", "url", "seen"], x + ([o["url"]] if len(x) == 6 else []))) for x in o["offices"]] + [gov(l) for l in o.get("governors", [])]}
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import build_district_governors; build_district_governors.add(out)
json.dump(out, open("docs/ask-places.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(P), len(D), len(C), len(out["offices"]), [x["en"] for x in P if not x.get("area")], [x["en"] for x in D if x["c"].startswith("12") and not x.get("area")])
