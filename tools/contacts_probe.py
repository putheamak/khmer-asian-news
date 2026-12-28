"""28 Dec 2026 (Mak: hospitals and health centres). The 2019 NSSF list (open data, CC BY-SA) and OpenStreetMap's health places. Prints only."""
import re, subprocess, urllib.request, json, collections
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
get = lambda u, t=90, data=None: urllib.request.urlopen(urllib.request.Request(u, headers=UA, data=data), timeout=t).read()
subprocess.run("sudo apt-get install -y -q poppler-utils", shell=True, capture_output=True)
B = "https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed/resource/"
open("/tmp/a.pdf", "wb").write(get(B + "ea3bd386-3ca5-461a-bc02-29625c53e020/download/nssf_health_en__08.07.2019.pdf"))
x = subprocess.run(["pdftotext", "-layout", "/tmp/a.pdf", "-"], capture_output=True, text=True).stdout; L = [l for l in x.split("\n") if l.strip()]
print("@@INFO", " ".join(subprocess.run(["pdfinfo", "/tmp/a.pdf"], capture_output=True, text=True).stdout.split())[:400])
print("@@COUNT", len(L), "director", sum("irector" in l for l in L), "fixed line 02x-07x", len(re.findall(r"\b0(2[3-6]|3[2-6]|4[2-4]|5[2-5]|6[2-5]|7[2-5]) ?\d{3} ?\d{3}", x)))
for a in (0, 300, 900, 1500):
    for l in L[a:a + 45]: print("@@T", re.sub(r" {3,}", "  |  ", l.strip())[:230])
    print("@@T -----")
q = '[out:json][timeout:150];area["ISO3166-1"="KH"][admin_level=2]->.a;(nwr["amenity"~"^(hospital|clinic|doctors)$"](area.a);nwr["healthcare"](area.a););out tags center;'
for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    try: d = json.loads(get(host, 170, ("data=" + urllib.request.quote(q)).encode()))["elements"]; break
    except Exception as e: print("@@OSM", host, repr(e)[:120]); d = []
k = collections.Counter(e["tags"].get("amenity") or e["tags"]["healthcare"] for e in d); print("@@OSM", len(d), k.most_common(9), "with phone", sum(bool(e["tags"].get("phone") or e["tags"].get("contact:phone")) for e in d), "health centres by name", sum(bool(re.search("health ?cent|មណ្ឌលសុខភាព", " ".join(e["tags"].values()), re.I)) for e in d))
