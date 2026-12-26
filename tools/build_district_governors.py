"""26 Dec 23:33: ask_offices.yaml (governors of khans, district_governors) + ask_contacts.yaml (pins) → docs/ask-places.json, parts G (code → name, M/F, date, page),
K (codes of the 33 cities; the others are districts, 12xx are khans) and pins (halls on OpenStreetMap).  Run: python3 tools/build_district_governors.py  (build_places.py runs it too)"""
import json, yaml
KRONG = "0106 0110 0203 0305 0403 0502 0509 0603 0708 0709 0811 0812 0813 0904 1002 1105 1308 1410 1505 1602 1710 1715 1801 1805 1806 1904 2006 2008 2108 2204 2302 2401 2506".split()


def add(places: dict) -> dict:
    o = yaml.safe_load(open("ask_offices.yaml", encoding="utf-8")); D = {str(d["c"]).zfill(4): d["c"] for d in places["D"]}; G = {}
    for line in [x for x in o["governors"] if len(x.split("|")[0]) == 4] + o["district_governors"]:
        c, km, en, sex, seen, url = line.split("|"); assert c in D and D[c] not in G and km and len(seen) == 10 and url.startswith("https://"), line
        G[D[c]] = [km, sex, seen, url]
    places["G"] = G; places["K"] = [D[c] for c in KRONG]; places["pins"] = {D[c]: v for c, v in yaml.safe_load(open("ask_contacts.yaml", encoding="utf-8"))["pins"].items()}
    return places


if __name__ == "__main__":
    f = "docs/ask-places.json"; p = add(json.load(open(f, encoding="utf-8"))); json.dump(p, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); print(len(p["G"]), "of", len(p["D"]), "governors,", len(p["pins"]), "halls on the map")
