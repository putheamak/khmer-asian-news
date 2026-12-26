"""Area and population of the 14 khans and 25 provinces from Wikipedia info boxes (one request, reads only). 26 Dec."""
import json, re, urllib.parse, urllib.request
K = "Chamkar Mon|Daun Penh|Prampir Makara|Tuol Kouk|Dangkao|Mean Chey|Russey Keo|Sen Sok|Pou Senchey|Chroy Changvar|Prek Pnov|Chbar Ampov|Boeng Keng Kang|Kamboul".split("|")
P = "Banteay Meanchey|Battambang|Kampong Cham|Kampong Chhnang|Kampong Speu|Kampong Thom|Kampot|Kandal|Koh Kong|Kratié|Mondulkiri|Preah Vihear|Prey Veng|Pursat|Ratanakiri|Siem Reap|Preah Sihanouk|Stung Treng|Svay Rieng|Takéo|Oddar Meanchey|Kep|Pailin|Tboung Khmum".split("|")
T = ["Khan " + k for k in K] + [p + " province" for p in P] + ["Phnom Penh"]
for i in range(0, len(T), 20):
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "titles": "|".join(T[i:i+20]), "redirects": 1, "prop": "revisions", "rvprop": "content|timestamp", "rvslots": "main", "format": "json", "formatversion": 2})
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "TapromAsk/1.0 (https://taprom.com)"}), timeout=30))
    red = {r["to"]: r["from"] for r in d["query"].get("redirects", [])}
    for p in d["query"]["pages"]:
        w = p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
        g = lambda k: (re.search(r"\|\s*" + k + r"\s*=\s*([^\n]*)", w) or [0, ""])[1].strip()[:90]
        print("PROBE wf", json.dumps([red.get(p["title"], p["title"]), p["title"], g("area_total_km2"), g("population_total"), g("population_as_of"), g("leader_name"), g("seat"), bool(w)], ensure_ascii=False))
