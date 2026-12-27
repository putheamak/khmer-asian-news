"""27 Dec 2026 (Mak: contact numbers). Reads public lists and prints how many rows have a phone number. Saves nothing on the site."""
import re, subprocess, urllib.request, json
from collections import Counter
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
def get(u, t=60, data=None):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA, data=data), timeout=t).read()
def run(name, fn):
    try: fn()
    except Exception as e: print("@@", name, "ERROR", repr(e)[:200])
TEL = re.compile(r"(?<!\d)0\d{1,2}[ .-]?\d{3}[ .-]?\d{3,4}(?!\d)")
def nssf():
    b = get("https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed/resource/4d887b34-020d-4909-b504-3063b216eddf/download/nss_contact_list-update__2022.pdf")
    open("/tmp/n.pdf", "wb").write(b); subprocess.run("which pdftotext || sudo apt-get install -y -q poppler-utils", shell=True, capture_output=True)
    t = subprocess.run(["pdftotext", "-layout", "/tmp/n.pdf", "-"], capture_output=True, text=True).stdout; L = t.split("\n")
    print("@@NSSF22 bytes", len(b), "letters", len(t), "lines", len(L), "numbers", len(TEL.findall(t)), "health centers", len(re.findall("Health Center|មណ្ឌលសុខភាព", t)), "referral", len(re.findall("Referral|បង្អែក", t)), "Director", len(re.findall("Director|នាយក|ប្រធាន", t)))
    print("\n".join("@@N " + l[:200] for l in L[:25] + L[len(L) // 2:len(L) // 2 + 25] if l.strip()))
def odc():
    seen = {}
    for q in ("administration contact", "contact phone district", "លេខទូរសព្ទ", "ទំនាក់ទំនង រដ្ឋបាល", "police contact", "health center phone"):
        d = json.loads(get("https://data.opendevelopmentmekong.net/api/3/action/package_search?rows=60&q=" + urllib.request.quote(q)))["result"]; print("@@Q", q, d["count"])
        for r in d["results"]:
            if re.search(r"contact|phone|hotline|ទូរស័?ព្ទ|ទំនាក់ទំនង", r["title"], re.I): seen[r["name"]] = r
    for n, r in seen.items(): print("@@ODC", n, "|", r["title"][:110], "|", len(r["resources"]), [x["url"][-60:] for x in r["resources"]][:2])
def ccc():
    h = get("https://www.ccc-cambodia.org/en/ngodb/ngo-information/1177").decode("utf8", "ignore"); x = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", h, flags=re.S)); i = x.lower().find("phone number")
    print("@@CCC", len(h), i, x[i - 200:i + 200]); m = get("https://www.ccc-cambodia.org/en/ngodb").decode("utf8", "ignore"); print("@@CCCLIST", len(m), len(set(re.findall(r"ngo-information/(\d+)", m))), re.findall(r"(?:of|Total)[^<]{0,40}<b>[\d,]+</b>|<b>[\d,]+</b> items", m)[:3])
def osm():
    q = '[out:json][timeout:120];area["ISO3166-1"="KH"][admin_level=2]->.a;(nwr["amenity"~"^(hospital|clinic|police|townhall|fire_station)$"](area.a);nwr["healthcare"](area.a);nwr["office"="government"](area.a););out tags;'
    d = json.loads(get("https://overpass-api.de/api/interpreter", 150, ("data=" + urllib.request.quote(q)).encode()))["elements"]; k = lambda e: e["tags"].get("amenity") or e["tags"].get("healthcare") or "gov office"
    print("@@OSM all", Counter(map(k, d)).most_common(10)); print("@@OSM with phone", Counter(k(e) for e in d if e["tags"].get("phone") or e["tags"].get("contact:phone")).most_common(10))
for n, f in (("nssf", nssf), ("odc", odc), ("ccc", ccc), ("osm", osm)): run(n, f)
