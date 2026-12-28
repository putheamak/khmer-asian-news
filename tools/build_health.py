"""docs/ask-health.json: public hospitals and health centres (28 Dec 2026, Mak). Input: data/health_2019.json (NSSF list, July 2019; personal numbers were removed before saving)
and data/health_points_2010.json (Ministry of Health / OCHA, CC BY). Communes and districts are matched by name to docs/ask-places.json. usage: python3 tools/build_health.py"""
import json, re, math, difflib, sys, unicodedata
from collections import Counter
PL = json.load(open("docs/ask-places.json")); D = {d["c"]: d for d in PL["D"]}; C = PL["C"]; P = {p["c"]: p for p in PL["P"]}
def k(s):                                                  # one sound for the many ways to write a Khmer name in Latin letters
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)); s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(1|i|ti muoy|muoy)\b", "1", s); s = re.sub(r"\b(2|ii|ti pir|pir)\b", "2", s); s = re.sub(r"\b(3|iii|ti bei|bei)\b", "3", s)
    for a, b in (("krorm", "kraom"), ("kroum", "kraom"), ("krom", "kraom"), ("cheung", "choeng"), ("choeung", "choeng"), ("thbong", "tboung"), ("tuek", "tek"), ("toek", "tek"), ("tropang", "trapeang"), ("preaek", "prek"), ("phsar", "psar"), ("phnum", "phnom"), ("beng", "boeng")): s = re.sub(rf"\b{a}\b", b, s)
    s = s.replace("ch", "c").replace("ph", "p").replace("th", "t").replace("kh", "k").replace("gn", "n").replace("ng", "n").replace("w", "v").replace("ck", "k").replace("q", "k").replace("bh", "b").replace("rl", "l")
    s = re.sub(r"(?<=[aeiou])[rhs](?=[^aeiou]|$)", "", s); s = re.sub(r"[aeiouy]+", "a", s); return re.sub(r"(.)\1+", r"\1", s.replace(" ", ""))
def sim(a, b):
    x, y = k(a), k(b); r = lambda u, v: difflib.SequenceMatcher(None, u, v).ratio()
    return 0 if not x or not y or (re.sub(r"\D", "", x) != re.sub(r"\D", "", y)) else .6 * r(x, y) + .4 * r(re.sub("[^a-z0-9]", "", a.lower()), re.sub("[^a-z0-9]", "", b.lower()))
def best(name, cand, key, low):
    s = sorted(((sim(name, key(c)), i) for i, c in enumerate(cand)), reverse=True)
    return cand[s[0][1]] if s and s[0][0] >= low and (len(s) == 1 or s[0][0] - s[1][0] > .04 or s[0][0] > .93) else None
PN = {"Mondulkiri": "11", "Ratanakiri": "16", "Kratie": "10", "Takeo": "21", "Tboung Khmum": "25", "Pailen": "24", "Kep": "23", "Bonteay Meanchey": "01", "Oddor Meancheay": "22", "Preah Preah Sihanouk": "18", "Steung Treng": "19", "Phnom Penh": "12"}
pc = lambda c: c[:2] if len(c) == 4 else "0" + c[0]
OK = {"Bouy", "Kep", "Sambuo", "Smorng Chhoeung", "Preah Neth Preah", "Rang Kesey Sangke", "Morodok", "Ang Bro Sre", "O’Ampil", "Bro Moy", "Kratie", "Mchou Prey 1", "Preah Brosob", "Brolay", "Pieny", "Mes Brochan", "Thmor Keo", "Bro Phnom", "Keopus"}
BAD = {"Kandal Chrum", "Prey Bak", "Buo", "Rolang Kroeung"}
KMH = {"Meanchey Referral": "មានជ័យ", "Sen Sok Cambodia": "មិត្តភាពកម្ពុជា-ចិន សែនសុខ", "Pochentong": "ពោធិ៍ចិនតុង", "Samdach Ouv": "សម្តេចឪ", "Chey Chumnas": "ជ័យជំនះ", "Lvie Em": "ល្វាឯម", "Oudong": "ឧដុង្គ", "Tropang Kroloeng": "ត្រពាំងក្រឡឹង", "Ang Rokar": "អង្គរកា",
  "Kampong Trolach": "កំពង់ត្រឡាច", "Neak loeurng": "អ្នកលឿង", "Chi Phou": "ជីភូ", "Mongkul Borey": "មិត្តភាពកម្ពុជា-ជប៉ុន មង្គលបូរី", "Baray Santuk": "បារាយណ៍-សន្ទុក", "Koh Sla": "ប៊ុន រ៉ានី ហ៊ុន សែន កោះស្លា", "Rokar Korng": "ប៊ុន រ៉ានី ហ៊ុន សែន រកាកោង", "16 Makara": "១៦ មករា", "Takeo Eye": "ភ្នែកតាកែវ"}
NAT = [("Calmette", "Calmette Hospital"), ("Angduong", "Preah Ang Duong Hospital"), ("Kossamak", "Preah Kossamak Hospital"), ("Khmer-Soviet", "Khmer-Soviet Friendship Hospital"), ("National Pediatric", "National Pediatric Hospital"), ("Kantha", "Kantha Bopha Children's Hospital"), ("Jayavarman", "Jayavarman VII Children's Hospital"), ("Tuberculosis", "Tuberculosis Hospital (CENAT)"), ("National Maternal", "National Maternal and Child Health Center")]
MOB = lambda x: len(re.sub(r"\D", "", x)) in ((3,) if x == "119" else (10,) if re.match("088|09[67]|071|031|038", x) else (9, 10) if re.match("012|0[2-7][2-6]", x) else (9,))
def ll(E, N, lon0=105):                                    # UTM 48N (WGS84) -> degrees
    a, e2, k0 = 6378137, .00669437999014, .9996; x, m = E - 500000, N / k0; mu = m / (a * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256)); e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    f = mu + (1.5 * e1 - 27 * e1**3 / 32) * math.sin(2 * mu) + (21 * e1**2 / 16) * math.sin(4 * mu) + (151 * e1**3 / 96) * math.sin(6 * mu); ep = e2 / (1 - e2); C1, T, s = ep * math.cos(f)**2, math.tan(f)**2, 1 - e2 * math.sin(f)**2
    n, r = a / math.sqrt(s), a * (1 - e2) / s**1.5; d = x / (n * k0)
    return [round(math.degrees(f - n * math.tan(f) / r * (d**2 / 2 - (5 + 3 * T + 10 * C1 - 4 * C1**2 - 9 * ep) * d**4 / 24)), 5), round(lon0 + math.degrees((d - (1 + 2 * T + C1) * d**3 / 6) / math.cos(f)), 5)]
rows, log = [], Counter()
for prov, n, name, amb, addr, tel in json.load(open("data/health_2019.json")):
    if re.search(r"clinic|clinin|matern(ity|t)|cabinet|polyclinic|RHAC|institut|international|private|polyclinc|^No\.?$|ngo\b|labor", name, re.I) and not re.search("National Maternal", name): log["private or not a place"] += 1; continue
    t = "H" if re.search("hospital", name, re.I) else "C" if re.search(r"health|center|centre", name, re.I) else "P" if re.search("post", name, re.I) else ""
    if not t: log["not known"] += 1; print("?", name, "|", addr); continue
    pn = prov.replace(" Province", "").strip(); p = PN.get(pn) or max(PL["P"], key=lambda x: sim(pn, x["en"]) + (pn == x["en"]))["c"]
    addr = re.sub(r"\s+", " ", re.sub(r"(Village|Sangkat|Commune)(?=[A-Z])", r"\1 ", addr)).strip(" ,"); parts = [x.strip() for x in addr.split(",")]
    dn = next((re.sub(r"\b(District|City|Khan|Kahn|Krong|Municipality)\b", "", x).strip() for x in parts if re.search(r"\b(District|City|Khan|Kahn|Krong)\b", x)), "")
    cn = next((re.sub(r"\b(Commune|Sangkat|Sankat|Sangakt)\b", "", x).strip() for x in parts if re.search(r"\b(Commune|Sangkat|Sankat|Sangakt)\b", x)), "")
    ds = [d for c, d in D.items() if pc(c) == p]; d = best(dn, ds, lambda x: x["en"], .62) if dn else None
    pool = [c for c in C if c[0][:-2] == d["c"]] if d else [c for c in C if pc(c[0][:-2]) == p]; c = best(cn, pool, lambda x: x[2], .6 if d else .85) if cn else None
    if c and d and sim(cn, c[2]) < .77 and cn not in OK: c = None                # below .77 one in three was another commune (checked by eye)
    if not c and cn: c = best(cn, [c for c in C if pc(c[0][:-2]) == p], lambda x: x[2], .9)          # districts were divided since 2019
    if cn in BAD: c = None
    if c: d = D[c[0][:-2]]
    core = re.sub(r"\b(Referral|Provincial|District|Hospital|Health|Center|Centre|Post|Former)\b", "", name).strip()
    km = c[1] if c and sim(core, c[2]) > .72 else d["km"] if d and t == "H" and sim(core, d["en"]) > .72 else P[p]["km"] if p and t == "H" and sim(core, P[p]["en"]) > .72 else ""
    if not km and t == "C" and d: x = best(core, [c for c in C if c[0][:-2] == d["c"]], lambda x: x[2], .86); km = x[1] if x else ""
    log["commune" if c else "district" if d else "province only"] += 1; log["km name"] += bool(km)
    km = next((v for a, v in KMH.items() if t == "H" and a in name), km)
    tels = lambda s: " / ".join(x for x in re.split(r" ?/ ?", s) if re.fullmatch(r"119|0\d{2}[ ]?\d{3} ?\d{3,4}", x) and MOB(x))
    rows.append({"t": t, "en": re.sub(r"\s+", " ", name), "core": core, "km": km, "p": p, "d": d["c"] if d else "", "c": c[0] if c else "", "v": re.sub(r"\bVillage\b", "", parts[0]).strip() if "Village" in parts[0] else "", "amb": tels(amb), "tel": "", "addr": addr, "s": round(sim(cn, c[2]), 2) if c else 0, "cn": cn, "ce": c[2] if c else ""})
M = json.load(open("data/health_points_2010.json"))
near = lambda r, x: sim(r["core"], x[4]) if r["t"] == x[0] else 0
for r in rows:                                             # the map point: same kind, same province (Tboung Khmum was Kampong Cham), same name, same district or commune name
    pe = [P[r["p"]]["en"]] + (["Kampong Cham"] if r["p"] == "25" else []); de = D[r["d"]]["en"] if r["d"] else ""
    cand = [x for x in M["points"] if any(sim(x[1], e) > .72 for e in pe) and (sim(x[2], de) > .7 or (r["ce"] and sim(x[3], r["ce"]) > .85))]
    s = sorted(((near(r, x), i) for i, x in enumerate(cand)), reverse=True)
    if s and s[0][0] > .8 and (len(s) == 1 or s[0][0] - s[1][0] > .05): r["pos"] = ll(*cand[s[0][1]][5:]); log["map point"] += 1
for d in {r["d"] for r in rows if r["d"]}:                  # a point more than ~50 km from the others of its district is another place with the same name
    L = [r for r in rows if r["d"] == d and r.get("pos")]
    if len(L) > 2:
        md = [sorted(r["pos"][i] for r in L)[len(L) // 2] for i in (0, 1)]
        for r in L:
            if abs(r["pos"][0] - md[0]) + abs(r["pos"][1] - md[1]) > .5: del r["pos"]; log["point dropped"] += 1
out = []
for (key, en), n in zip(NAT, M["national"]):
    nd = lambda x: x.replace("្ដ", "្ត"); p = next(x["c"] for x in PL["P"] if x["km"] == n["pname"]); d = next((c for c, x in D.items() if pc(c) == p and nd(x["km"]) == nd(n["dname"])), ""); o = next((r for r in rows if key in r["en"]), None)
    st = " ".join(x for x in ((("លេខ " + n["building"].replace("#", "")) if n["building"] else ""), n["street"]) if x)
    out.append({"t": "N", "en": en, "km": n["facilitnam"].replace("ជ័យវរន្ម័ទី៧", "ជ័យវរ្ម័នទី៧"), "p": p, "d": d, "a": f"{st}, សង្កាត់{n['cname']}".replace("២៧៨/២៨៨/៩៥", "ផ្លូវ ៩៥ កែងផ្លូវ ២៧៨"), "amb": o["amb"] if o else "", "web": n["web"], "pos": [float(n["Lat"]), float(n["Long"])]})
    if o: rows.remove(o)
for r in rows:
    out.append({k2: v for k2, v in {"t": r["t"], "en": r["en"], "km": r["km"], "p": r["p"], "d": r["d"], "c": r["c"], "v": r["v"], "a": "" if r["c"] else r["addr"], "amb": r["amb"], "pos": r.get("pos")}.items() if v})
for f in out:                                            # 28 Dec: spelling mistakes of the source; the khan of today (Boeng Keng Kang, new in 2019) for the national hospitals
    if f["t"] == "N":
        f["km"] = f["km"].replace("គន្ធបុប្ជា", "គន្ធបុប្ផា"); f["a"] = f["a"].replace("មុនី្នវង្ស", "មុន្នីវង្ស").replace("ព្រះមុនី្ន", "ព្រះមុន្នី").replace("សហពន្ធ័រុស្ស៊ី", "សហព័ន្ធរុស្ស៊ី").replace("វិថី ជីវពល (៩០) កែង វិថី", "វិថីជីវពល (៩០) កែងវិថី")
        if f["en"].startswith(("Khmer-Soviet", "Tuberculosis")): f["d"] = "1213"
KM = {"Chbar Ampov": "ច្បារអំពៅ", "Tuol Kork": "ទួលគោក", "Doun Penh": "ដូនពេញ", "Steung Mean Chey": "ស្ទឹងមានជ័យ", "Pou Senchey": "ពោធិ៍សែនជ័យ", "7 Makara": "៧មករា", "Samaki": "សាមគ្គី", "Tuol Svay Prey": "ទួលស្វាយព្រៃ", "Anlong Kngan": "អន្លង់ក្ងាន"}
for f in out:                                            # well-known names of Phnom Penh without a Khmer name in the source
    k = f["en"].replace(" Health Center", "")
    if f["p"] == "12" and f["t"] == "C" and not f.get("km") and k in KM: f["km"] = KM[k]
# 28 Dec 16:05 (Mak: ok to both): the places of NSSF's own page, saved by Mak (data/nssf/12.json). n = from that page; P = private partner clinic. The page shows only 24 of Phnom Penh's.
NEW = {"វិទ្យាស្ថានជាតិសុខភាពសាធារណៈ": "National Institute of Public Health", "មន្ទីរពេទ្យព្រះកេតុមាលា": "Preah Ket Mealea Hospital", "មណ្ឌលសុខភាពតំណាក់ត្រយឹង": "Damnak Trayueng Health Center",
       "មណ្ឌលសុខភាពកន្ទោក": "Kantaok Health Center", "មណ្ឌលសុខភាពស្ពានថ្ម": "Spean Thma Health Center"}
flat = lambda t: re.sub(r"\s", "", t).translate(str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")).replace("ច្បារអំពៅ១", "ច្បារអំពៅទី១").replace("ផ្សារថ្មី៣", "ផ្សារថ្មីទី៣").replace("ចោមចៅ១", "ចោមចៅទី១")
for x in json.load(open("data/nssf/12.json")):
    com = max((c for c in PL["C"] if c[0].startswith("12") and "សង្កាត់" + flat(c[1]) in flat(x["a"])), key=lambda c: len(c[1]))[0]
    if x["km"] == "មន្ទីរពេទ្យបង្អែកមានជ័យ":              # its map point there is 14 km off: the address only
        m = next(f for f in out if f["en"].startswith("Meanchey Referral")); m.pop("pos", None); m.pop("a", None); m.update(d=com[:4], c=com, v="ព្រែកតាឡុង៣", n=1); continue
    if x["t"] != "P" and x["km"] not in NEW: continue
    a = re.split(r"\s*សង្កាត់", x["a"])[0].replace("ផ្លូបេតុង", "ផ្លូវបេតុង").replace("2,564", "2564").strip(" ,")
    f = {"t": x["t"], "en": NEW.get(x["km"], x["km"]), "km": x["km"].replace("មណ្ឌលសុខភាព", "") if x["t"] == "C" else x["km"], "p": "12", "d": com[:4], "c": com, "n": 1}
    if x["t"] == "C": f["v"] = a.replace("ភូមិ", "")
    elif "គ្មានលេខ" not in a or "ផ្លូវលេខ" in a: f["a"] = a.replace("ផ្ទះគ្មានលេខ ", "")
    if x["pos"]: f["pos"] = x["pos"]
    out.append(f)
json.dump({"checked": "2026-12-28", "list": "2019-07", "F": out}, open("docs/ask-health.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), dict(log), Counter(r["t"] for r in out), "with ambulance", sum(bool(r.get("amb")) for r in out))
if "-v" in sys.argv:
    for r in rows:
        if not r["c"]: print(r["p"], r["d"], r["en"], "|", r["addr"])
