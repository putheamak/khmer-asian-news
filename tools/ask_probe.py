"""Read-only: which official pages can the Ask library read, and what do they say? (workflow "Facebook box probe", video = ask-probe)"""
import os, re, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, "."); from khmerasian import asklib
Path("shots/ask").mkdir(parents=True, exist_ok=True)
U = """https://www.service.gov.kh/
https://www.service.gov.kh/service/101370
https://www.service.gov.kh/sitemap.xml
https://www.mpwt.gov.kh/kh/public-services/driver-s-license
https://www.mpwt.gov.kh/en/public-services/driver-s-license
https://www.mpwt.gov.kh/en/public-services
https://www.mpwt.gov.kh/en/public-services/vehicle-registration
https://id.gdi.gov.kh/សេវាសាធារណៈ
https://news.gdi.gov.kh/posts/24110
https://news.gdi.gov.kh/posts/23991
https://news.gdi.gov.kh/category/id
https://www.nssf.gov.kh/
https://www.nssf.gov.kh/?p=3267
https://cambodiantr.gov.kh/?p=1992
https://onlinedmk.owso.gov.kh/
https://www.evisa.gov.kh/
https://www.evisa.gov.kh/information/faqs
https://www.immigration.gov.kh/
https://www.immigration.gov.kh/en/
https://www.mfaic.gov.kh/en/visa
https://www.mfaic.gov.kh/
https://www.arrival.gov.kh/
https://www.tax.gov.kh/en/
https://www.tax.gov.kh/
https://fwcms.mlvt.gov.kh/
https://www.mlvt.gov.kh/
https://www.mlmupc.gov.kh/
https://www.khmersme.gov.kh/en/laws-and-regulations/business-licenses/
https://www.police.gov.kh/
https://www.moi.gov.kh/""".split("\n")
if os.environ.get("WORDS"): U = os.environ["WORDS"].split()
for n, u in enumerate(U):
    q = urllib.parse.quote(u, safe=":/?&=%#")
    try:
        raw = asklib.fetch(q); t, x = asklib.page_text(raw)
        Path(f"shots/ask/{n:02}.html").write_text(raw, encoding="utf-8")
        Path(f"shots/ask/{n:02}.txt").write_text(u + "\n" + t + "\n" + x, encoding="utf-8")
        print("ASK", f"{n:02}", len(raw), len(x), u, "|", t[:70], "| ROBOT" if asklib.robot_page(x) else "", flush=True)
    except Exception as e: print("ASK", f"{n:02}", "FAIL", u, repr(e)[:110], flush=True)
