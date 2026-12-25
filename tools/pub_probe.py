"""Read-only: the key-findings pages of the first Cambodia Publications (words only, to write our own summaries from). Keeps no PDF."""
import json, re, subprocess, urllib.request, urllib.parse
from pathlib import Path
Path("shots").mkdir(exist_ok=True); OUT = {}
N = "https://nis.gov.kh/wp-content/uploads/"; W = "https://documents.worldbank.org/curated/en/"
U = {"cses": N + "2026/12/Cambodia-Socio-Economic-Survey-2025-26_EN.pdf", "cas": N + "2026/11/CAS2025_Final-Report_EN.pdf", "clfs": N + "2026/09/CLFS_2025_Main_Report_ENG_V16_1_9_2026_chinda_Appendex.pdf",
 "census": N + "2025/09/Final-General-Population-Census-2019-English.pdf", "cac": N + "2025/09/2-CAC2023-Main-Report_EN.pdf", "dhs": "https://dhsprogram.com/pubs/pdf/FR377/FR377.pdf",
 "green": W + "099112025080542203/pdf/P179157-750fa21b-f56b-4858-8de1-a8a0d68cc62a.pdf", "teach": W + "099112025063533367/pdf/P500538-ac660f2c-6260-41b9-9394-ec0047eee4d6.pdf", "time": W + "099112025063511800/pdf/P500538-e6832570-ab54-4599-b8d4-1bd9fb8baf46.pdf",
 "digi": W + "099438507112463260/pdf/IDU-267200a5-304c-45af-975e-6c767fe14b24.pdf", "shop": W + "099033126210524315/pdf/P178134-72f4032e-d3e4-495e-b7b2-adc0f9e8f7b8.pdf", "city": W + "099062426233012175/pdf/P504484-fe2fd90d-5dc2-4dcb-ac23-e87a4557fcf6.pdf",
 "blue": W + "099556207032341413/pdf/IDU00eec67aa0872b04096088cd02fda633553f1.pdf", "ceu12": W + "099120826110522633/pdf/P519920-18947224-9c0e-48fb-8521-8c3265a3f9c6.pdf", "ceu6": W + "099060826021523553/pdf/P506814-10b627b2-862d-4011-b5f4-7d13dd9d522b.pdf"}
for k, u in U.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; TapromPublications/0.1; +https://taprom.com)"}), timeout=120).read(); Path("/tmp/x.pdf").write_bytes(b)
        P = subprocess.run(["pdftotext", "-l", "60", "/tmp/x.pdf", "-"], capture_output=True, text=True).stdout.split("\f"); P = [re.sub(r"[ \t]+", " ", re.sub(r"\n{2,}", "\n", p)).strip() for p in P]
        hit = [i for i, p in enumerate(P) if re.search(r"executive summary|key findings|highlights|main findings|summary of (the )?(key )?(findings|results)|abstract", p[:260], re.I) and not re.search(r"\.{8,}", p)]
        lic = [m for p in P[:8] for m in re.findall(r"[^\n]{0,160}(?:Creative Commons|All rights reserved|[Rr]ights and [Pp]ermissions|CC BY)[^\n]{0,260}", p)][:4]
        aut = [p[:900] for p in P[:14] if re.search(r"acknowledg", p[:200], re.I)][:1]
        i = hit[0] if hit else 4; OUT[k] = {"bytes": len(b), "pages": len(P), "hits": hit[:12], "first": P[0][:500] + " // " + (P[1][:500] if len(P) > 1 else ""), "lic": lic, "ack": aut, "text": "\n---\n".join(P[i:i + 6])[:13000]}
        print("==", k, len(b), len(P), hit[:8], flush=True)
    except Exception as e: print("== FAILED", k, repr(e)[:140], flush=True)
Path("shots/pubs.json").write_text(json.dumps(OUT, ensure_ascii=False))
