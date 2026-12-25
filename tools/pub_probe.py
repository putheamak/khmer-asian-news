"""Read-only: the publishers' own pages of the first Cambodia Publications: title, author, date, words of the page, files."""
import html, json, re, urllib.parse, urllib.request
from pathlib import Path
Path("shots").mkdir(exist_ok=True); OUT = {}
C = "https://cdri.org.kh/publication/"
U = [C + x for x in ("unlocking-new-sources-of-agricultural-growth-assessing-the-role-of-finance-in-modern-agricult", "after-adoption-use-skill-and-rules-for-generative-ai-in-cambodian-higher-education", "the-role-of-digital-platforms-and-cross-border-trade-in-cambodian-firm-performance", "from-access-to-adoption-strengthening-citizen-engagement-with-cambodia-s-digital-government-s", "reintegrating-cambodia-s-return-migrants-gender-employment-and-livelihood-challenges", "life-after-return-understanding-reintegration-success-and-pathways-of-cambodia-s-return-migra", "hydrological-dynamics-and-implications-for-integrated-water-resources-management-of-boeng-sne", "the-human-ecology-of-the-tonle-sap-the-human-nature-conditions-in-the-context-of-climate-chan", "women-led-groups-as-pathways-to-women-s-empowerment-and-one-health-practices-in-cambodian-agr")] + \
 ["https://nis.gov.kh/en/" + x + "/" for x in ("general-population-census-of-cambodia", "cambodia-economic-census_1", "census-of-agriculture-of-cambodia", "cambodia-socio-economic-survey", "cambodia-agriculture-survey", "cambodia-demographic-and-health-survey-2021-22", "cambodia-labour-force-survey", "reports-and-publications")] + \
 ["https://dhsprogram.com/publications/publication-FR377-DHS-Final-Reports.cfm", "https://cambodia.un.org/en/317223-annual-results-report-2025", "https://cambodia.un.org/en/317057-cambodia-horizon-scan-2026", "https://www.imf.org/en/publications/cr/issues/2025/12/02/cambodia-2025-article-iv-consultation-press-release-staff-report-and", "https://www.ilo.org/all-publications-for-country?cf0=351",
  "https://data.opendevelopmentcambodia.net/library_record/cambodia-public-debt-statistical-bulletin-vol-32", "https://cdri.org.kh/publication?page=4", "https://cdri.org.kh/publication/type/policy-briefs", "https://cdri.org.kh/publication/type/research-reports"]
for u in U:
    try:
        t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "TapromPublications/0.1 (+https://taprom.com)"}), timeout=30).read().decode("utf-8", "replace")
        txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style|nav|footer|header)\b[\s\S]*?</\1>|<[^>]+>", " ", t)))
        L = [(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", b)).strip()[:160], urllib.parse.urljoin(u, html.unescape(a))) for a, b in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)]
        OUT[u] = {"text": txt[:14000], "files": [x for x in L if re.search(r"\.pdf|download|wpdmdl", x[1])][:40], "meta": re.findall(r'<meta[^>]+(?:name|property)="([^"]+)"[^>]+content="([^"]*)"', t)[:40]}
        print("==", len(txt), u, flush=True)
    except Exception as e: print("== FAILED", u, repr(e)[:120], flush=True)
Path("shots/pubs.json").write_text(json.dumps(OUT, ensure_ascii=False))
