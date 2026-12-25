"""Read-only: find words or a number in the report files of one entry of docs/publications.json, and in its page.
Workflow "Facebook box probe", video = pub-find, words = "<entry id> <regex>"."""
import io, json, os, re, urllib.parse, urllib.request, subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pypdf"], check=True)
from pypdf import PdfReader
Path("shots").mkdir(exist_ok=True); Path("shots/x").write_text("x")
i, rx = os.environ["WORDS"].split(" ", 1); p = next(x for x in json.loads(Path("docs/publications.json").read_text())["items"] if x["id"] == i)
for u in (p.get("files") or {}).values():
    b = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#"), headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()
    r = PdfReader(io.BytesIO(b)); n = 0; print("FIND", u[-60:], len(r.pages), "pages", flush=True)
    for k, g in enumerate(r.pages, 1):
        t = re.sub(r"\s+", " ", g.extract_text() or "")
        for m in re.finditer(rx, t):
            n += 1
            if n <= 25: print("FIND p", k, "|", t[max(0, m.start() - 130):m.end() + 130], flush=True)
    print("FIND total", n)
