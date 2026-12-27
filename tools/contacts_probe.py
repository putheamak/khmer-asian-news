"""27 Dec 2026 (Mak: contact numbers). Reads public lists and prints how many rows have a phone number. Saves nothing on the site."""
import re, subprocess, urllib.request, json, sys
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)"}
def get(u, t=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
def run(name, fn):
    try: fn()
    except Exception as e: print("@@", name, "ERROR", repr(e)[:200])
def nssf():
    b = get("https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed/resource/ea3bd386-3ca5-461a-bc02-29625c53e020/download/nssf_health_en__08.07.2019.pdf")
    open("/tmp/n.pdf", "wb").write(b); subprocess.run("which pdftotext || sudo apt-get install -y -q poppler-utils", shell=True, capture_output=True); t = subprocess.run(["pdftotext", "-layout", "/tmp/n.pdf", "-"], capture_output=True, text=True).stdout
    L = [l for l in t.split("\n") if re.search(r"\b0\d{2}[ -]?\d{3}", l)]
    print("@@ NSSF bytes", len(b), "lines", t.count("\n"), "lines with a number", len(L)); print("\n".join("@@N " + l[:230] for l in t.split("\n")[:70]))
def ds():
    d = json.loads(get("https://data.opendevelopmentmekong.net/api/3/action/package_show?id=7512a926-4c00-41f3-bb8a-4a928f45aeed"))["result"]
    for r in d["resources"]: print("@@DS", r["format"], r["name"], r["url"], r.get("last_modified"))
def ccc():
    for n in ("4855", "1", "100", "1177", "3000", "5200"):
        h = get(f"https://www.ccc-cambodia.org/en/ngodb/ngo-information/{n}").decode("utf8", "ignore"); x = re.sub(r"<[^>]+>|\s+", " ", h)
        i = x.find("Contact Information"); print("@@CCC", n, x[i:i + 260])
    print("@@ROBOTS", get("https://www.ccc-cambodia.org/robots.txt").decode()[:300].replace("\n", " / "))
def osm():
    q = '[out:json][timeout:120];area["ISO3166-1"="KH"][admin_level=2]->.a;(nwr["amenity"~"^(hospital|clinic|police|townhall|fire_station)$"](area.a);nwr["healthcare"](area.a);nwr["office"="government"](area.a););out tags;'
    d = json.loads(urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter", data=("data=" + urllib.request.quote(q)).encode(), headers=UA), timeout=150).read())["elements"]
    from collections import Counter
    k = lambda e: e["tags"].get("amenity") or e["tags"].get("healthcare") or "gov office"
    print("@@OSM all", Counter(map(k, d)).most_common(12)); print("@@OSM with phone", Counter(k(e) for e in d if e["tags"].get("phone") or e["tags"].get("contact:phone")).most_common(12))
for n, f in (("nssf", nssf), ("ds", ds), ("ccc", ccc), ("osm", osm)): run(n, f)
