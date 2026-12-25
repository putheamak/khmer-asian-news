"""Read-only: the key-findings pages of the first Cambodia Publications (words only, to write our own summaries from). Keeps no PDF."""
import json, re, subprocess, urllib.request, urllib.parse
from pathlib import Path
Path("shots").mkdir(exist_ok=True); OUT = {}
N = "https://nis.gov.kh/wp-content/uploads/"; W = "https://documents.worldbank.org/curated/en/"
U = {"cses": N + "2026/12/Cambodia-Socio-Economic-Survey-2025-26_EN.pdf", "cas": N + "2026/11/CAS2025_Final-Report_EN.pdf", "census": N + "2025/09/Final-General-Population-Census-2019-English.pdf", "cac": N + "2025/09/2-CAC2023-Main-Report_EN.pdf"}
for k, u in U.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; TapromPublications/0.1; +https://taprom.com)"}), timeout=120).read(); Path("/tmp/x.pdf").write_bytes(b)
        P = subprocess.run(["pdftotext", "-l", "60", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout.split("\f"); P = [re.sub(r"[ \t]+", " ", re.sub(r"\n{2,}", "\n", p)).strip() for p in P]
        hit = [i for i, p in enumerate(P) if re.search(r"executive summary|key findings|highlights|main findings|summary of (the )?(key )?(findings|results)|abstract", p[:260], re.I) and not re.search(r"\.{8,}", p)]
        lic = [m for p in P[:8] for m in re.findall(r"[^\n]{0,160}(?:Creative Commons|All rights reserved|[Rr]ights and [Pp]ermissions|CC BY)[^\n]{0,260}", p)][:4]
        aut = [p[:900] for p in P[:14] if re.search(r"acknowledg", p[:200], re.I)][:1]
        i = hit[0] if hit else 4; OUT[k] = {"all": P, "bytes": len(b), "pages": len(P), "hits": hit[:12], "first": P[0][:500] + " // " + (P[1][:500] if len(P) > 1 else ""), "lic": lic, "ack": aut, "text": "\n---\n".join(P[i:i + 6])[:13000]}
        print("==", k, len(b), len(P), hit[:8], flush=True)
    except Exception as e: print("== FAILED", k, repr(e)[:140], flush=True)
Path("shots/pubs.json").write_text(json.dumps(OUT, ensure_ascii=False))
