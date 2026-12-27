"""27 Dec 2026 (Mak: contact numbers). Reads Open Development Cambodia's contact files and prints what they hold. Saves nothing on the site."""
import re, urllib.request, json, csv, io
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
TEL = re.compile(r"(?<!\d)(?:\+?855|0)?[ -]?\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}(?!\d)")
for n in ("contact-detail-of-commune-administrative", "district-administration-contact", "contact-numbers-fourteen-inspection-de-la-police-khan", "contact-list-of-chief-police-commissioners-in-cambodia",
          "contact-number-of-provincial-health-department", "list-of-contact-numbers-for-answering-questions-on-obtaining-cambodian-national-id-card-and-residen", "contact-list-for-edc-customers", "address-and-contact-information-of-one-window-service-offices",
          "contact-numbers-of-the-ministry-of-women-s-affairs-and-the-capital-provincial-department-of-women-s", "contact-numbers-of-the-13-municipal-district-police-inspectorships-and-116-administrative-police-ch"):
    try:
        r = json.loads(get("https://data.opendevelopmentmekong.net/api/3/action/package_show?id=" + n))["result"]; ex = {k: str(r.get(k))[:260] for k in r if re.search("date|source|temporal|issued|licen[cs]e_(id|title)|notes|modif", k, re.I) and r.get(k)}
        print("@@DS", n, json.dumps(ex, ensure_ascii=False)[:1100])
        for x in r["resources"]:
            if x["format"].upper() != "CSV": continue
            t = get(x["url"]).decode("utf-8-sig", "replace"); R = list(csv.reader(io.StringIO(t))); 
            print("@@CSV", x["url"][-60:], "rows", len(R) - 1, "with phone", sum(bool(TEL.search(" ".join(c for c in q if not re.fullmatch(r"\d{4,8}", c.strip())))) for q in R[1:]), "| head", R[0])
            for q in R[1:4] + R[len(R) // 2:len(R) // 2 + 2]: print("@@   ", [c[:45] for c in q])
    except Exception as e: print("@@", n, "ERROR", repr(e)[:200])
