"""Read-only: publication details about Cambodia from open catalogues (World Bank, Crossref, OpenAlex) and publishers' pages. Saves shots/pubs.json."""
import json, re, urllib.parse, urllib.request
from pathlib import Path
Path("shots").mkdir(exist_ok=True); OUT = {}
UA = "TapromPublications/0.1 (+https://taprom.com; mailto:support@taprom.com)"
def get(u, n=30):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=n); return r.read().decode("utf-8", "replace")
def sec(n, f):
    try: OUT[n] = f(); print("==", n, len(OUT[n]), flush=True)
    except Exception as e: OUT[n] = []; print("==", n, "FAILED", repr(e)[:160], flush=True)
def wds(q):
    d = json.loads(get("https://search.worldbank.org/api/v3/wds?format=json&rows=25&count_exact=Cambodia&fl=docdt,display_title,abstracts,authr,url,url_friendly_title,docty,lang,pdfurl,guid&srt=docdt&order=desc&strdate=2021-01-01&qterm=" + urllib.parse.quote(q)))
    return [x for x in d.get("documents", {}).values() if isinstance(x, dict) and x.get("display_title")]
for q in ("economic update", "poverty assessment", "education learning", "agriculture", "climate development report", "jobs skills", "health"): sec("wb:" + q, lambda q=q: wds(q))
def cr(q):
    d = json.loads(get("https://api.crossref.org/works?rows=25&filter=from-pub-date:2020-01-01,has-abstract:true,has-license:true&select=DOI,title,author,issued,container-title,publisher,abstract,license,URL,type,is-referenced-by-count&query.bibliographic=" + urllib.parse.quote(q)))
    return [x for x in d["message"]["items"] if "ambodia" in (x.get("title") or [""])[0] or "onle Sap" in (x.get("title") or [""])[0]]
for q in ("Cambodia Tonle Sap fisheries", "Cambodia education", "Cambodia garment workers", "Cambodia rice farmers climate", "Cambodia public health", "Cambodia water Mekong", "Cambodia microfinance", "Cambodia tourism Angkor"): sec("cr:" + q, lambda q=q: cr(q))
sec("openalex", lambda: json.loads(get("https://api.openalex.org/works?per-page=5&search=Cambodia"))["results"])
def page(u):
    t = get(u); L = [(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", b)).strip()[:160], urllib.parse.urljoin(u, a)) for a, b in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)]
    return [x for x in dict.fromkeys(L) if len(x[0]) > 18][:90]
for n, u in {"cdri": "https://cdri.org.kh/publication", "cdri2": "https://cdri.org.kh/publication?page=2", "nis": "https://nis.gov.kh/en/annual-report/", "nis2": "https://nis.gov.kh/?p=4319", "adb": "https://www.adb.org/publications/countries/cambodia", "imf": "https://www.imf.org/en/Countries/KHM", "odc": "https://data.opendevelopmentcambodia.net/library_record", "unicef": "https://www.unicef.org/cambodia/reports", "undp": "https://www.undp.org/cambodia/publications", "ilo": "https://www.ilo.org/cambodia", "moeys": "https://moeys.gov.kh/en", "nbc": "https://www.nbc.gov.kh/english/publications/annual_reports.php", "dhs": "https://dhsprogram.com/publications/publication-FR377-DHS-Final-Reports.cfm", "mrc": "https://www.mrcmekong.org/publications/", "unpop": "https://cambodia.un.org/en/resources/publications"}.items(): sec("page:" + n, lambda u=u: page(u))
Path("shots/pubs.json").write_text(json.dumps(OUT, ensure_ascii=False))
