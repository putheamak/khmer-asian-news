"""28 Dec (Mak: "compile more publications related Cambodia"): candidates from sources other than the World Bank. Reads only open catalogues made for machines
(OpenAlex, CGSpace, WHO IRIS, UNESDOC, Crossref) and CDRI's public pages. Workflow "Facebook box probe", video = pub-harvest2. Output: shots/cand2.json."""
import html, json, re, time, urllib.parse, urllib.request
from pathlib import Path
UA = {"User-Agent": "TapromPublications/0.3 (+https://taprom.com; mailto:hello@taprom.com)", "Accept": "application/json,text/html;q=0.9"}; Path("shots").mkdir(exist_ok=True); out = []
def get(u, t=60): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read().decode("utf-8", "replace")
clean = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()
def unab(ix): return " ".join(t for _, t in sorted((p, t) for t, ps in (ix or {}).items() for p in ps))
def oa(tag, flt, search="", n=25, sort="cited_by_count:desc"):
    try:
        time.sleep(1.5); d = json.loads(get("https://api.openalex.org/works?per-page=%d&sort=%s&filter=%s%s&mailto=hello@taprom.com" % (n, sort, flt, "&search=" + urllib.parse.quote(search) if search else ""))); k = 0
        for w in d["results"]:
            L = w.get("primary_location") or {}; S = L.get("source") or {}; B = w.get("best_oa_location") or {}; a = unab(w.get("abstract_inverted_index"))
            if len(a) < 450: continue
            k += 1; out.append({"src": tag, "title": clean(w["title"]), "date": w["publication_date"], "type": w["type"], "doi": w.get("doi"), "journal": S.get("display_name"), "org": S.get("host_organization_name"), "doaj": S.get("is_in_doaj"), "licence": B.get("license"), "oa": w["open_access"]["is_oa"], "cited": w["cited_by_count"], "page": L.get("landing_page_url"), "pdf": B.get("pdf_url"), "retracted": w.get("is_retracted"),
                "authors": [x["author"]["display_name"] for x in w["authorships"]][:12], "nauth": len(w["authorships"]), "kh": sum("KH" in (x.get("countries") or []) for x in w["authorships"]), "abstract": clean(a)})
        print("HARV", tag, search, d["meta"]["count"], k, flush=True)
    except Exception as e: print("HARV", tag, search, repr(e)[:140], flush=True)
base = "title.search:cambodia|cambodian|khmer|angkor|tonle|phnom,has_abstract:true,from_publication_date:"
for q in ("history Angkor archaeology", "Khmer Rouge memory", "Khmer language", "Buddhism pagoda", "arts heritage tourism", "Khmer Empire", "museum temple conservation", "local government decentralization", "commune council", "public administration reform", "courts law justice", "land rights", "tax revenue", "digital government", "civil society", "corruption accountability", "tuberculosis", "malaria", "diabetes hypertension", "mental health", "maternal health", "HIV", "nutrition children", "ageing elderly", "disability", "drinking water sanitation", "road traffic injury", "air pollution", "solar electricity energy", "urban flooding", "hydropower dam", "deforestation forest", "sand mining river", "wildlife elephant", "groundwater arsenic", "rice variety yield", "livestock", "aquaculture", "cashew cassava rubber", "agricultural cooperative", "microfinance", "garment factory", "tourism economy", "remittances migration", "e-commerce digital payment", "youth employment skills", "early grade reading", "inclusive education", "STEM education", "English teaching", "higher education research"):
    oa("journal", base + "2015-01-01,type:article,open_access.is_oa:true,best_oa_location.license:cc-by|cc-by-nc|cc-by-sa|cc-by-nc-nd,primary_location.source.type:journal", q, 12)
for org, name in (("I1343153564", "ADB?"),): pass
for t in ("report", "book", "book-chapter"):
    for pg in ("Asian Development Bank", "UNICEF", "International Labour Organization", "FAO", "WorldFish", "IFPRI", "UNDP", "WHO", "policy", "survey"): oa("report", base + "2015-01-01,type:%s,open_access.is_oa:true" % t, pg, 25)
oa("adb", "doi_starts_with:10.22617,title.search:cambodia,from_publication_date:2014-01-01", "", 100, "publication_date:desc"); oa("fao", "doi_starts_with:10.4060,title.search:cambodia", "", 100, "publication_date:desc"); oa("ifpri", "doi_starts_with:10.2499,title.search:cambodia", "", 50, "publication_date:desc"); oa("imf", "doi_starts_with:10.5089,title.search:cambodia,from_publication_date:2017-01-01", "", 60, "publication_date:desc"); oa("oecd", "doi_starts_with:10.1787,title.search:cambodia", "", 30, "publication_date:desc")
def crossref(pfx, tag):
    try:
        d = json.loads(get("https://api.crossref.org/prefixes/%s/works?query.title=cambodia&rows=60&mailto=hello@taprom.com" % pfx)); k = 0
        for w in d["message"]["items"]:
            t = clean((w.get("title") or [""])[0])
            if not re.search("cambodia", t + " ".join(w.get("subtitle") or []), re.I): continue
            k += 1; out.append({"src": tag, "title": t + (": " + clean(w["subtitle"][0]) if w.get("subtitle") else ""), "date": "-".join("%02d" % x for x in (w.get("issued", {}).get("date-parts") or [[0]])[0] if x), "type": w["type"], "doi": "https://doi.org/" + w["DOI"], "org": w.get("publisher"), "authors": [clean(a.get("given", "") + " " + a.get("family", a.get("name", ""))) for a in w.get("author", [])], "abstract": clean(w.get("abstract")), "licence": (w.get("license") or [{}])[0].get("URL")})
        print("HARV crossref", tag, k, flush=True)
    except Exception as e: print("HARV crossref", tag, repr(e)[:140], flush=True)
for p, t in (("10.22617", "adb"), ("10.4060", "fao"), ("10.5089", "imf"), ("10.1787", "oecd"), ("10.54394", "ilo"), ("10.2499", "ifpri"), ("10.18356", "un"), ("10.1355", "iseas"), ("10.30852", "undp")): crossref(p, t)
def dspace(host, tag, q, n=60):                                                  # DSpace 7 public search API
    try:
        d = json.loads(get("https://%s/server/api/discover/search/objects?query=%s&dsoType=item&size=%d%s" % (host, urllib.parse.quote(q), n, "" if "cgiar" in host else "&sort=dc.date.issued,DESC"))); L = d["_embedded"]["searchResult"]["_embedded"]["objects"]; k = 0
        for o in L:
            i = o["_embedded"]["indexableObject"]; m = i["metadata"]; g = lambda *ks: next((m[x][0]["value"] for x in ks if m.get(x)), "")
            a = clean(g("dcterms.abstract", "dc.description.abstract", "dc.description"))
            if len(a) < 300: continue
            k += 1; out.append({"src": tag, "title": clean(g("dc.title")), "date": g("dcterms.issued", "dc.date.issued"), "type": g("dcterms.type", "dc.type"), "page": g("dc.identifier.uri") or "https://%s/handle/%s" % (host, i["handle"]), "authors": [x["value"] for x in m.get("dc.contributor.author", [])][:12], "org": g("dcterms.publisher", "dc.publisher"), "licence": g("dcterms.license", "dc.rights"), "abstract": a, "lang": g("dcterms.language", "dc.language.iso")})
        print("HARV", tag, len(L), k, flush=True)
    except Exception as e: print("HARV", tag, repr(e)[:160], flush=True)
dspace("cgspace.cgiar.org", "cgiar", 'cambodia'); dspace("iris.who.int", "who", 'dc.title:cambodia'); dspace("digitalarchive.worldfishcenter.org", "worldfish", "dc.title:cambodia"); dspace("openknowledge.fao.org", "faokn", "dc.title:cambodia")
for u in ("https://data.unesco.org/api/explore/v2.1/catalog/datasets/doc001/records?limit=60&where=title%20like%20%22cambodia%22", "https://unesdoc.unesco.org/api/explore/v2.1/catalog/datasets/doc001/records?limit=60&where=title%20like%20%22cambodia%22"):
    try:
        d = json.loads(get(u)); print("HARV unesco", d.get("total_count"), list((d.get("results") or [{}])[0])[:20], flush=True); out += [{"src": "unesco", **{k: v for k, v in r.items() if isinstance(v, (str, list, int))}, "title": str(r.get("title"))} for r in d.get("results") or []]; break
    except Exception as e: print("HARV unesco", repr(e)[:140], flush=True)
for u in ("https://cdri.org.kh/publications", "https://cdri.org.kh/", "https://cdri.org.kh/sitemap.xml"):
    try: t = get(u); print("HARV cdri", u, len(t), sorted(set(re.findall(r'(?:href="|<loc>)(https?://cdri\.org\.kh/[^"<#]+)', t)))[:60], flush=True)
    except Exception as e: print("HARV cdri", u, repr(e)[:120], flush=True)
import http.cookiejar
for x in out:                                                                     # no abstract in the register: the publisher's own page says what it is about (a refusal stays a refusal)
    if len(x.get("abstract") or "") < 200 and x["src"] in ("adb", "undp", "ilo", "fao", "un", "ifpri") and x.get("doi"):
        try:
            time.sleep(1); q = urllib.request.urlopen(urllib.request.Request(x["doi"], headers=UA), timeout=40); t = q.read().decode("utf-8", "replace"); m = [clean(z) for z in re.findall(r'<meta[^>]+(?:og:description|name="description")[^>]+content="([^"]+)"', t)]; b = clean(re.sub(r"<(script|style|nav|footer|header)\b.*?</\1>", " ", t, flags=re.S)); x["page"] = q.url; x["abstract"] = max(m, key=len, default=""); x["body"] = b[:3000]; print("HARV page", x["src"], len(b), q.url[:90], flush=True)
        except Exception as e: print("HARV page", x["src"], x["doi"], repr(e)[:80], flush=True)
have = {re.sub(r"\W", "", x["title"].lower())[:60] for x in json.loads(Path("docs/publications.json").read_text())["items"]}; seen, uniq = set(), []
for x in out:
    k = re.sub(r"\W", "", x["title"].lower())[:60]
    if k and k not in seen and k not in have and not x.get("retracted"): seen.add(k); uniq.append(x)
Path("shots/cand2.json").write_text(json.dumps(uniq, ensure_ascii=False)); from collections import Counter; print("HARV total", len(uniq), Counter(x["src"] for x in uniq))
