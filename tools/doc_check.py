"""30 Dec 2026 (Mak): checks the PDF documents that Pages upload, before anyone can open them (workflow "Document check").
1. ClamAV, a real virus scanner. 2. The PDF itself: no scripts, no hidden files, no program start, no password, readable, 1–500 pages.
Fail closed: if the scanner does not work, nothing is approved and the files keep waiting.
Try one file by hand: python3 tools/doc_check.py file.pdf      Self-test of the scanner and the rules: python3 tools/doc_check.py --selftest"""
import hashlib, hmac, io, json, os, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
import pikepdf
API = os.environ.get("DOC_API", "https://taprom.com")
BAD_KEYS = {"/JavaScript": "a script", "/JS": "a script", "/Launch": "a program start", "/EmbeddedFiles": "hidden files", "/EmbeddedFile": "hidden files", "/EF": "hidden files",
            "/RichMedia": "embedded media", "/XFA": "an active form", "/ImportData": "an active form", "/SubmitForm": "a form that sends data"}
BAD_S = {"/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/RichMediaExecute", "/Rendition", "/GoToE"}

def pdf_rules(data: bytes) -> dict:
    try: pdf = pikepdf.open(io.BytesIO(data))
    except pikepdf.PasswordError: return {"ok": False, "why": "the PDF has a password"}
    except Exception: return {"ok": False, "why": "the PDF cannot be read"}
    with pdf:
        if pdf.is_encrypted: return {"ok": False, "why": "the PDF is locked"}
        n = len(pdf.pages)
        if not 1 <= n <= 500: return {"ok": False, "why": f"the PDF has {n} pages (1 to 500 allowed)"}
        links, seen = [], 0
        def look(o, depth=0):
            nonlocal seen
            seen += 1
            if depth > 40 or seen > 2_000_000: raise ValueError("too complex")
            if isinstance(o, (pikepdf.Dictionary, pikepdf.Stream)):
                d = o.stream_dict if isinstance(o, pikepdf.Stream) else o
                for k in d.keys():
                    if k in BAD_KEYS: return BAD_KEYS[k]
                    v = d.get(k)
                    if k == "/S" and isinstance(v, pikepdf.Name) and str(v) in BAD_S: return "an active action"
                    if k == "/Subtype" and isinstance(v, pikepdf.Name) and str(v) in ("/FileAttachment", "/RichMedia", "/Movie", "/Screen", "/3D"): return "hidden files or media"
                    if k == "/URI" and isinstance(v, pikepdf.String):
                        u = urllib.parse.urlparse(str(v)); h = (u.hostname or "").removeprefix("www.")
                        if u.scheme and u.scheme.lower() not in ("http", "https", "mailto", "tel"): return "a dangerous link"
                        if h and h not in links: links.append(h)
                    if not getattr(v, "is_indirect", False) and (r := look(v, depth + 1)): return r
            elif isinstance(o, pikepdf.Array):
                for v in o:
                    if not getattr(v, "is_indirect", False) and (r := look(v, depth + 1)): return r
            return None
        try:
            for o in pdf.objects:
                if why := look(o): return {"ok": False, "why": "the PDF contains " + why}
            if why := look(pdf.trailer): return {"ok": False, "why": "the PDF contains " + why}
        except Exception: return {"ok": False, "why": "the PDF cannot be read"}
        return {"ok": True, "pages": n, "links": links[:12]}

def virus(path: str) -> str | None:
    """None = clean; a name = found. Any other answer of the scanner stops the job (nothing is approved)."""
    r = subprocess.run(["clamscan", "--no-summary", "--max-filesize=20M", "--max-scansize=200M", "--alert-exceeds-max=yes", path], capture_output=True, text=True, timeout=300)
    if r.returncode == 0: return None
    if r.returncode == 1: return r.stdout.strip().split(": ")[-1].replace(" FOUND", "")
    raise SystemExit("the virus scanner does not work: " + (r.stderr or r.stdout)[:300])

def check(data: bytes) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data); f.flush()
        if v := virus(f.name): return {"ok": False, "why": "the virus scanner found something: " + v}
    return pdf_rules(data)

def samples() -> dict:
    def make(fn, **kw):
        p = pikepdf.new(); p.add_blank_page(); fn(p); b = io.BytesIO(); p.save(b, **kw); return b.getvalue()
    D, N = pikepdf.Dictionary, pikepdf.Name
    js = lambda: D(S=N.JavaScript, JS="app.alert(1)")
    os_ = dict(object_stream_mode=pikepdf.ObjectStreamMode.generate)
    link = lambda u: lambda p: p.pages[0].__setitem__("/Annots", pikepdf.Array([p.make_indirect(D(Type=N.Annot, Subtype=N.Link, Rect=[0, 0, 9, 9], A=D(S=N.URI, URI=u)))]))
    def att(p): p.attachments["x.exe"] = b"MZ"
    return {"clean": (make(lambda p: None), True), "clean, packed": (make(lambda p: None, **os_), True), "web link": (make(link("https://www.cdri.org.kh/a")), True),
            "script at opening": (make(lambda p: p.Root.__setitem__("/OpenAction", js())), False), "script, packed": (make(lambda p: p.Root.__setitem__("/OpenAction", p.make_indirect(js())), **os_), False),
            "script in a page": (make(lambda p: p.pages[0].__setitem__("/AA", D(O=js()))), False), "program start": (make(lambda p: p.Root.__setitem__("/OpenAction", D(S=N.Launch, F="cmd.exe"))), False),
            "hidden file": (make(att), False), "password": (make(lambda p: None, encryption=pikepdf.Encryption(owner="a", user="b")), False), "locked": (make(lambda p: None, encryption=pikepdf.Encryption(owner="a", user="")), False),
            "dangerous link": (make(link("file:///c:/x.exe")), False), "not a PDF": (b"%PDF-1.7 nonsense", False)}

def selftest(rules_only=False, quick=False) -> bool:
    """quick (every real run): all PDF rules, but the virus scanner is started only twice — a clean file and the test virus."""
    good = True
    for name, (data, want) in samples().items():
        r = (pdf_rules if rules_only or quick and name != "clean" else check)(data); ok = r["ok"] is want; good &= ok; print("PASS" if ok else "FAIL", name, r)
    if not rules_only:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:      # the harmless test text that every virus scanner must report
            f.write(b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD" + b"-ANTIVIRUS-TEST-FILE!$H+H*"); f.flush(); v = virus(f.name)
        good &= bool(v); print("PASS" if v else "FAIL", "the scanner finds the standard test virus:", v)
    return good

def job(method, path="", data=None):
    key = hmac.new(os.environ["DOC_JOB_SECRET"].encode(), b"cards-job", hashlib.sha256).hexdigest()
    r = urllib.request.Request(API + "/api/job/docs" + path, data=data, method=method, headers={"X-Job-Key": key, "User-Agent": "khmerasian-docs", "Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=60).read()

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] in ("--selftest", "--rules"): sys.exit(not selftest(a[0] == "--rules"))
    if a: print(check(open(a[0], "rb").read())); sys.exit()
    if not selftest(quick=True): sys.exit("self-test failed: nothing was approved")
    for _ in range(6):                                   # files that arrive while we work are taken too
        docs = json.loads(job("GET"))["docs"]; print("WAITING", len(docs))
        if not docs: break
        for d in docs:
            try: data = job("GET", "/" + d["key"])
            except urllib.error.HTTPError as e: print("GONE", e.code); continue          # deleted in the meantime: the others go on
            r = check(data); print("DOC", d["key"].split("/")[1][:8], r["ok"], r.get("why", ""), r.get("pages", ""))      # no names in the public log
            job("POST", "/" + d["key"], json.dumps(r).encode())
