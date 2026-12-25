"""Read-only: candidates for docs/publications.json from open catalogues — World Bank documents API and OpenAlex (peer-reviewed, open access),
plus CDRI's own publication pages. Workflow "Facebook box probe", video = pub-harvest. Output: shots/cand.json (title, authors, abstract, licence)."""
import html, time, json, re, urllib.parse, urllib.request
from pathlib import Path
UA = {"User-Agent": "TapromPublications/0.1 (+https://taprom.com)"}; Path("shots").mkdir(exist_ok=True); out = []
def get(u, t=60): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read().decode("utf-8", "replace")
def j(u): return json.loads(get(u))
F = "display_title,docdt,abstracts,authr,docty,lang,url,repnb,guid,count,pdfurl"
for y in range(2019, 2027):
    for os_ in (0, 100, 200):
        try:
            d = j("https://search.worldbank.org/api/v3/wds?format=json&rows=100&os=%d&count_exact=Cambodia&lang_exact=English&strdate=%d-01-01&enddate=%d-12-31&fl=%s" % (os_, y, y, F)); n = 0
            for k, v in (d.get("documents") or {}).items():
                a = (v.get("abstracts") or {}); a = a.get("cdata!") if isinstance(a, dict) else a
                if k == "facets" or not a or len(a) < 400 or re.search(r"Plan|Assessment|Paper$|Audit|Procurement|Letter|Agreement|Supervision|Implementation|Appraisal|Board|Information", v.get("docty") or "") and not re.search("Working|Research|Economic|Publication", v.get("docty") or ""): continue
                out.append({"src": "wb", "title": re.sub(r"\s+", " ", v.get("display_title", "")), "date": v.get("docdt", "")[:10], "type": v.get("docty"), "abstract": re.sub(r"\s+", " ", a), "url": v.get("url"), "authors": [x.get("authr") for x in (v.get("authors") or {}).values()] if isinstance(v.get("authors"), dict) else v.get("authr"), "repnb": v.get("repnb")}); n += 1
            print("HARV wb", y, os_, d.get("total"), n, flush=True)
            if int(d.get("total") or 0) <= os_ + 100: break
        except Exception as e: print("HARV wb", y, repr(e)[:120], flush=True)
def unab(ix):
    w = sorted((p, t) for t, ps in (ix or {}).items() for p in ps); return " ".join(t for _, t in w)
for s in ("cited_by_count:desc", "publication_date:desc"):
    for pg in (1,):
        for topic in ("education school", "teacher", "higher education", "agriculture farmers", "rice", "fisheries fish", "Tonle Sap", "climate change adaptation", "economy growth", "small business", "microfinance debt", "migration", "garment workers", "social protection", "urban Phnom Penh", "energy electricity", "waste plastic", "tourism", "digital", "Khmer Rouge", "land", "indigenous", "gender women", "mental health", "road safety"):
            try:
                time.sleep(6)
                d = j("https://api.openalex.org/works?per-page=12&page=%d&sort=%s&filter=title.search:cambodia,type:article,open_access.is_oa:true,best_oa_location.license:cc-by,from_publication_date:2016-01-01,has_abstract:true&search=%s&mailto=putheamak@users.noreply.github.com" % (pg, s, urllib.parse.quote(topic)))
                for w in d["results"]:
                    L = w.get("primary_location") or {}; S = L.get("source") or {}
                    out.append({"src": "oa", "q": topic, "title": html.unescape(re.sub(r"<[^>]+>", "", w["title"] or "")), "date": w["publication_date"], "doi": w.get("doi"), "journal": S.get("display_name"), "doaj": S.get("is_in_doaj"), "licence": (w.get("best_oa_location") or {}).get("license"), "lver": (w.get("best_oa_location") or {}).get("version"), "cited": w["cited_by_count"], "retracted": w.get("is_retracted"),
                                "authors": [a["author"]["display_name"] for a in w["authorships"]][:12], "nauth": len(w["authorships"]), "kh": sum("KH" in (a.get("countries") or []) for a in w["authorships"]), "abstract": unab(w["abstract_inverted_index"])})
            except Exception as e: print("HARV oa", topic, repr(e)[:120], flush=True)
for pg in range(1, 7):
    try:
        t = get("https://cdri.org.kh/publications?page=%d" % pg)
        if pg == 1: Path("shots/cdri.html").write_text(t)
        L = sorted(set(re.findall(r'href="(https://cdri\.org\.kh/publication/[^"#?]+)"', t))); print("HARV cdri", pg, len(L), flush=True)
        for u in L:
            if any(x.get("url") == u for x in out): continue
            p = get(u); b = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|nav|footer|header)\b.*?</\1>", " ", p, flags=re.S))))
            out.append({"src": "cdri", "title": html.unescape((re.search(r"<title>(.*?)</title>", p, re.S) or [0, ""])[1]).strip(), "url": u, "text": b[:3500]})
    except Exception as e: print("HARV cdri", pg, repr(e)[:120], flush=True)
seen, uniq = set(), []
for x in out:
    k = re.sub(r"\W", "", x["title"].lower())[:80]
    if k and k not in seen: seen.add(k); uniq.append(x)
Path("shots/cand.json").write_text(json.dumps(uniq, ensure_ascii=False)); print("HARV total", len(uniq), {s: sum(x["src"] == s for x in uniq) for s in ("wb", "oa", "cdri")})
