"""28 Dec 2026 (Mak: hospitals and health centres). 2019 NSSF list as a table (personal numbers are dropped HERE, before anything is printed) + the Ministry of Health's 2010 points. Prints only."""
import re, subprocess, sys, urllib.request, json, collections, csv, io
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pdfplumber"]); import pdfplumber
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
get = lambda u, t=90: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
B = "https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed/resource/"
open("/tmp/a.pdf", "wb").write(get(B + "ea3bd386-3ca5-461a-bc02-29625c53e020/download/nssf_health_en__08.07.2019.pdf"))
NUM = r"\d[\d /-]{6,}\d"
def office(cell):                              # numbers of the place only: a cell that names any person's role gives nothing
    c = re.sub(r"\s+", " ", cell or "")
    return "" if re.search(r"irect|eput|dmin|ccount|hief|taff|urse|octor|Mr|Ms|\bDr", c, re.I) else " / ".join(re.sub(r"\s+", " ", x).strip() for x in re.split(r"/|,", c) if re.search(r"\d{2}", x))
prov, rows, heads = "", [], collections.Counter()
with pdfplumber.open("/tmp/a.pdf") as pdf:
    for pg in pdf.pages:
        ev = [(t.bbox[1], "t", t) for t in pg.find_tables()]
        for w in pg.extract_text_lines(): 
            m = re.match(r"^\s*(\d{1,2}) ?/ ?-? ?([A-Z][A-Za-z ]+)", w["text"])
            if m: ev.append((w["top"], "p", m[2].strip()))
        for _, k, v in sorted(ev, key=lambda e: e[0]):
            if k == "p": prov = v; continue
            for r in v.extract():
                r = [re.sub(r"\s+", " ", c or "").strip() for c in r]; heads[len(r)] += 1
                if len(r) >= 5 and not re.search("Phone Number|Health Facility$", " ".join(r)): rows.append([prov, *r])
print("@@SHAPE", dict(heads), "rows", len(rows)); out = []
for r in rows:
    if len(r) != 7: print("@@ODD", len(r), [re.sub(NUM, "#", c)[:40] for c in r]); continue
    p, n, name, amb, tel, _, addr = r
    if not n and out and not name: out[-1][4] += " " + addr; continue
    out.append([p, n, name, office(amb), addr, office(tel)])
print("@@KEPT", len(out), "with ambulance", sum(bool(o[3]) for o in out), "with office phone", sum(bool(o[5]) for o in out), collections.Counter(o[0] for o in out))
for o in out: print("@@R " + json.dumps(o, ensure_ascii=False))
r = json.loads(get("https://data.opendevelopmentmekong.net/api/3/action/package_show?id=801eed84-77a8-43de-b4a6-8aafd02ebd1f"))["result"]
print("@@MOH", r["name"], r.get("license_id"), str(r.get("notes_translated") or r.get("notes"))[:300])
for x in r["resources"]:
    print("@@RES", x["format"], x["name"], x["url"][-90:])
    if x["format"].upper() in ("CSV", "GEOJSON"):
        try: t = get(x["url"]).decode("utf-8-sig", "replace"); print("@@S", len(t), t[:700].replace("\n", " ⏎ "))
        except Exception as e: print("@@E", repr(e)[:100])
