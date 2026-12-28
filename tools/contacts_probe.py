"""28 Dec 2026 (Mak: hospitals and health centres). Looks at NSSF's page of partner health facilities (25 provinces). Prints only; saves nothing on the site."""
import re, subprocess, urllib.request, urllib.parse, html
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
def get(u, t=60):
    u = urllib.parse.quote(urllib.parse.unquote(u), safe=":/?&=%#"); r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t); return r.read(), r.headers.get("Last-Modified")
PAGE = "https://www.nssf.gov.kh/មូលដ្ឋានសុខាភិបាលដៃគូ/"
import sys
try: b, _ = get(sys.argv[1] if len(sys.argv) > 1 else "https://www.nssf.gov.kh/%E1%9E%98%E1%9E%BC%E1%9E%9B%E1%9E%8A%E1%9F%92%E1%9E%8B%E1%9E%B6%E1%9E%93%E1%9E%9F%E1%9E%BB%E1%9E%81%E1%9E%B6%E1%9E%97%E1%9E%B7%E1%9E%94%E1%9E%B6%E1%9E%9B%E1%9E%8A%E1%9F%83%E1%9E%82%E1%9E%BC/")
except Exception as e: print("@@PAGE ERROR", e); raise SystemExit
h = b.decode("utf8", "ignore"); L = [(html.unescape(u), re.sub(r"<[^>]+>|\s+", " ", t).strip()) for u, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', h, re.S)]
L = [x for x in L if re.search(r"\.pdf|\.xlsx?|drive\.google|\.jpe?g|\.png", x[0], re.I) or "តារាង" in x[1]]
print("@@PAGE", len(h), "links", len(L), "tables", h.count("<table"), "modified", re.findall(r'(?:dateModified|modified_time)[^0-9]{1,20}([\d-]{10})', h)[:2])
subprocess.run("sudo apt-get install -y -q poppler-utils", shell=True, capture_output=True)
for i, (u, t) in enumerate(L):
    print("@@L", i, u[-150:], "|", t[:90])
    if not u.lower().endswith(".pdf"): continue
    try:
        d, m = get(u); open("/tmp/a.pdf", "wb").write(d); info = subprocess.run(["pdfinfo", "/tmp/a.pdf"], capture_output=True, text=True).stdout
        x = subprocess.run(["pdftotext", "-layout", "/tmp/a.pdf", "-"], capture_output=True, text=True).stdout
        fonts = subprocess.run(["pdffonts", "/tmp/a.pdf"], capture_output=True, text=True).stdout.split("\n")[2:5]
        print("@@   bytes", len(d), "modified", m, "|", " ".join(re.findall(r"(?:Pages|CreationDate|Page size|Producer): +(.*)", info)), "| letters", len(x), "numbers", len(re.findall(r"0\d\d[ -]?\d{3}[ -]?\d{3,4}|[០-៩]{3} [០-៩]{3} [០-៩]{3,4}", x)), "| fonts", [f[:36].strip() for f in fonts])
        if i in (0, 5): print("\n".join("@@T " + l[:210] for l in x.split("\n") if l.strip())[:3800])
    except Exception as e: print("@@   ERROR", repr(e)[:150])
