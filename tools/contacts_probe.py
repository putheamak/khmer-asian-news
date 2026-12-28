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
P0 = re.compile(r"^\s*(\d{1,2}) ?/ ?-? ?([A-Z][A-Za-z ]+)")
prov, out, cur = "", [], None
def close():
    global cur
    if cur and any(cur[1:]):
        n, name, amb, tel, _, addr = cur; j = lambda c: re.sub(r"\s+", " ", " ".join(c)).strip()
        if j(name) and not re.search("Phone Number|Facilit|LIST OF|Total", j(name)): out.append([prov, j(n), j(name), office(j(amb)), j(addr), office(j(tel))])
    cur = [[], [], [], [], [], []]
close()
with pdfplumber.open("/tmp/a.pdf") as pdf:
    for pg in pdf.pages:
        ev = [(t.bbox[1], "t", t) for t in pg.find_tables()] + [(w["top"], "p", P0.match(w["text"])[2].strip()) for w in pg.extract_text_lines() if P0.match(w["text"]) and re.search("rovince|Phnom Penh", w["text"])]
        for _, k, v in sorted(ev, key=lambda e: e[0]):
            if k == "p": close(); prov = v; continue
            close()
            for r in v.extract():
                r = [re.sub(r"\s+", " ", c or "").strip() for c in r]
                if not any(r): close(); continue
                m = next((P0.match(c) for c in r if P0.match(c) and re.search("rovince|Phnom Penh", c)), None)
                if m: close(); prov = m[2].strip(); continue
                if len(r) == 6: c = r
                else:                                      # merged tables: number, name and address only
                    left = [x for x in r[:3] if x]; num = next((x for x in left if re.fullmatch(r"\d{1,3}", x)), ""); nm = next((x for x in left if not re.fullmatch(r"\d{1,3}", x)), "")
                    ad = next((x for x in reversed(r[3:]) if re.search(r"[A-Za-z]{4}", x) and not re.search(r"irector|Shift|Facilit|Hospital|Health Center", x)), ""); c = [num, nm, "", "", "", ad]
                for a, b in zip(cur, c):
                    if b: a.append(b)
close(); import base64, gzip
print("@@KEPT", len(out), "with ambulance", sum(bool(o[3]) for o in out), "with office phone", sum(bool(o[5]) for o in out), "no number", sum(not o[1] for o in out), collections.Counter(o[0] for o in out))
b = base64.b64encode(gzip.compress(json.dumps(out, ensure_ascii=False).encode())).decode()
for i in range(0, len(b), 3000): print("@@B " + b[i:i + 3000])
for host in ("https://data.opendevelopmentcambodia.net", "https://data.opendevelopmentmekong.net"):
    try: r = json.loads(get(host + "/api/3/action/package_show?id=801eed84-77a8-43de-b4a6-8aafd02ebd1f"))["result"]; break
    except Exception as e: print("@@E", host, repr(e)[:100]); r = {"resources": []}
print("@@MOH", r.get("name"), r.get("license_id"), str(r.get("notes_translated") or r.get("notes"))[:400])
for x in r["resources"]:
    print("@@RES", x["format"], x["name"], x["url"][-100:])
    if x["format"].upper() in ("CSV", "GEOJSON", "JSON"):
        try: t = get(x["url"]).decode("utf-8-sig", "replace"); print("@@S", len(t), t[:600].replace("\n", " ⏎ ").replace("\r", ""))
        except Exception as e: print("@@E", repr(e)[:100])
