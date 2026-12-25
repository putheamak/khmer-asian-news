"""Read-only: which open sources of calls for proposals can we read, and what do they hold for Cambodia / the Mekong? Saves nothing."""
import json, re, sys, urllib.parse, urllib.request
sys.path.insert(0, "."); from khmerasian.collect import google_news_url, parse_feed
UA = "Mozilla/5.0 (compatible; TapromFundingRadar/0.1; +https://taprom.com)"
PL = re.compile(r"cambodia|mekong|asean|southeast asia|lao|viet ?nam|myanmar|thailand", re.I)
def get(u, data=None, h=None):
    r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers={"User-Agent": UA, **(h or {})}), timeout=30); return r.status, r.read().decode("utf-8", "replace")
def sec(n, f):
    print(f"\n=== {n}")
    try: f()
    except Exception as e: print("FAILED", repr(e)[:200])
def gg():
    for k in ("Cambodia", "Mekong", "Southeast Asia", "ASEAN"):
        d = json.loads(get("https://api.grants.gov/v1/api/search2", json.dumps({"keyword": k, "oppStatuses": "posted|forecasted", "rows": 25}).encode(), {"Content-Type": "application/json"})[1])["data"]
        print(k, d["hitCount"]); [print("  ", x["title"][:110], "|", x["agency"][:40], "|", x.get("closeDate")) for x in d["oppHits"][:8]]
sec("Grants.gov", gg)
def eu():
    B = "xBOUNDx"; q = {"bool": {"must": [{"terms": {"type": ["1", "2", "8"]}}, {"terms": {"status": ["31094501", "31094502"]}}]}}
    for t in ("Cambodia", "Mekong", "ASEAN", '"Southeast Asia"'):
        body = "".join(f'--{B}\r\nContent-Disposition: form-data; name="{n}"; filename="blob"\r\nContent-Type: application/json\r\n\r\n{v}\r\n' for n, v in (("query", json.dumps(q)), ("languages", '["en"]'))) + f"--{B}--\r\n"
        d = json.loads(get("https://api.tech.ec.europa.eu/search-api/prod/rest/search?apiKey=SEDIA&pageSize=20&pageNumber=1&text=" + urllib.parse.quote(t), body.encode(), {"Content-Type": f"multipart/form-data; boundary={B}"})[1])
        print(t, d.get("totalResults"))
        for r in d.get("results", [])[:8]:
            m = r.get("metadata", {}); print("  ", str((m.get("title") or [r.get("summary")])[0])[:110], "|", (m.get("deadlineDate") or [""])[0][:10], "|", (m.get("identifier") or [""])[0])
sec("EU Funding & Tenders", eu)
def wb():
    for c in ("KH", "LA", "VN"):
        d = json.loads(get(f"https://search.worldbank.org/api/v2/procnotices?format=json&rows=15&project_ctry_code_exact={c}&srt=noticedate&order=desc")[1]); print(c, d.get("total"))
        for r in (d.get("procnotices") or [])[:6]: print("  ", r.get("noticedate"), "|", r.get("notice_type"), "|", str(r.get("bid_description") or r.get("project_name"))[:90], "|", str(r.get("submission_deadline_date") or r.get("submission_date"))[:10], "|", r.get("project_ctry_name"))
sec("World Bank notices", wb)
for n, u in {"fundsforNGOs": "https://www2.fundsforngos.org/feed/", "fundsforNGOs Cambodia": "https://www2.fundsforngos.org/tag/cambodia/feed/", "US Embassy Cambodia": "https://kh.usembassy.gov/feed/", "GI-TOC": "https://globalinitiative.net/feed/", "Mekong Institute": "https://mekonginstitute.org/feed/",
             "Asia Climate Grants": "https://asiaclimategrants.substack.com/feed", "ASEAN Foundation": "https://www.aseanfoundation.org/feed", "CEPF": "https://www.cepf.net/rss.xml", "Open Development Mekong": "https://opendevelopmentmekong.net/feed/", "MRC": "https://www.mrcmekong.org/feed/",
             "CCC Cambodia": "https://www.ccc-cambodia.org/en/feed", "ReliefWeb": "https://reliefweb.int/updates/rss.xml?search=%22call+for+proposals%22+Cambodia", "NGO Forum": "https://ngoforum.org.kh/feed/", "UNPP": "https://www.unpartnerportal.org/api/public/projects/open/?format=json", "UN Women": "https://asiapacific.unwomen.org/en/rss-feeds/calls-for-proposals"}.items():
    def f():
        s, t = get(u); T = [re.sub(r"<!\[CDATA\[|\]\]>", "", x).strip() for x in re.findall(r"<item>.*?<title>(.*?)</title>", t, re.S)]; print(s, len(t), "items", len(T)); [print("  ", x[:130]) for x in ([x for x in T if PL.search(x)] or T)[:6]]
        if not T: print("  ", t[:150].replace("\n", " "))
    sec(n, f)
def rb():
    for h in ("www2.fundsforngos.org", "kh.usembassy.gov", "globalinitiative.net", "asiaclimategrants.substack.com"):
        try: print(h, "|", get(f"https://{h}/robots.txt")[1][:260].replace("\n", " / "))
        except Exception as e: print(h, e)
sec("robots", rb)
def gn():
    for q, ed in (('"call for proposals" Cambodia', "us"), ('"call for proposals" Mekong', "us"), ('"request for proposals" OR "funding opportunity" Cambodia', "us"), ('"small grants" Mekong OR Cambodia', "us"), ('"call for proposals" ASEAN OR "Southeast Asia"', "us"), ('"expression of interest" Cambodia', "us"), ("អំពាវនាវដាក់សំណើគម្រោង OR សំណើគម្រោង ជំនួយឥតសំណង", "kh")):
        L = parse_feed({"name": "f", "url": google_news_url(q, "30d", ed), "lang": "en"}, 24 * 31); print(q, len(L)); [print("  ", (x["published"] or "")[:10], x["title"][:110], "|", x["source"]) for x in L[:9]]
sec("Google News 30 days", gn)
