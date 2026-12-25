"""Read-only: details for the first Cambodia Publications: World Bank reports (all years), chosen DOIs, publishers' own pages."""
import html, json, re, urllib.parse, urllib.request
from pathlib import Path
Path("shots").mkdir(exist_ok=True); OUT = {}
UA = "TapromPublications/0.1 (+https://taprom.com)"
def get(u, n=30):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=n); return r.read().decode("utf-8", "replace")
def sec(n, f):
    try: OUT[n] = f(); print("==", n, len(OUT[n]), flush=True)
    except Exception as e: OUT[n] = []; print("==", n, "FAILED", repr(e)[:160], flush=True)
def wds(y, ty):
    d = json.loads(get(f"https://search.worldbank.org/api/v3/wds?format=json&rows=40&count_exact=Cambodia&docty_exact={urllib.parse.quote(ty)}&strdate={y}-01-01&enddate={y}-12-31&fl=docdt,display_title,abstracts,authr,url,docty,lang,pdfurl,guid,repnb&srt=docdt&order=desc"))
    return [x for x in d.get("documents", {}).values() if isinstance(x, dict) and x.get("display_title")]
for y in range(2019, 2027):
    for ty in ("Report", "Working Paper", "Brief", "Publication"): sec(f"wb{y}:{ty}", lambda: wds(y, ty))
D = "10.1111/fme.12683 10.3390/w13141904 10.1111/lre.12317 10.3390/w12092462 10.3389/feduc.2024.1328023 10.1371/journal.pgph.0001768 10.1371/journal.pgph.0002954 10.1371/journal.pgph.0001440 10.61945/cjbar.2022.4.2.3 10.61945/cjbar.2024 10.5539/jas.v16n2p1 10.61945/cjbar.2023.5.2.08 10.61945/cjbar.2020.2.1.5 10.1136/bmjopen-2021-049254 10.3390/su14052747 10.61945/cjbar.2023.5.1.3 10.3390/educsci13060565 10.1108/ijced-08-2020-0049".split()
for d in D: sec("doi:" + d, lambda: [json.loads(get("https://api.crossref.org/works/" + d))["message"]])
def page(u):
    t = get(u); return [u, re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", t)))[:6000], [(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", b)).strip()[:180], urllib.parse.urljoin(u, a)) for a, b in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)][:160]]
for u in ("https://cdri.org.kh/publication", "https://cdri.org.kh/publication?page=2", "https://cdri.org.kh/publication?page=3", "https://nis.gov.kh/?p=637", "https://nis.gov.kh/?p=1206", "https://nis.gov.kh/?p=1307", "https://nis.gov.kh/en/annual-report/", "https://www.nis.gov.kh/nis/2019PHC/", "https://dhsprogram.com/publications/publication-FR377-DHS-Final-Reports.cfm", "https://www.mrcmekong.org/publications/", "https://cambodia.un.org/en/resources/publications"): sec("page:" + u, lambda: page(u))
Path("shots/pubs.json").write_text(json.dumps(OUT, ensure_ascii=False))
