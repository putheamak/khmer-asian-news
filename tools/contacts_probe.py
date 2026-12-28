"""28 Dec 2026: the Ministry of Health's points of 2010 (Open Development Cambodia, CC BY). Prints them packed; saves nothing on the site."""
import urllib.request, json, csv, io, zipfile, sqlite3, base64, gzip
UA = {"User-Agent": "Mozilla/5.0 (Taprom.com directory check; hello@taprom.com)", "Accept": "*/*"}
get = lambda u, t=90: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
r = json.loads(get("https://data.opendevelopmentcambodia.net/api/3/action/package_show?id=801eed84-77a8-43de-b4a6-8aafd02ebd1f"))["result"]; out = {}
for x in r["resources"]:
    u, f = x["url"], x["url"].split("/")[-1]
    try:
        if f.endswith("geojson.zip"):
            z = zipfile.ZipFile(io.BytesIO(get(u)))
            for n in z.namelist():
                if n.endswith("json") and "__MACOSX" not in n:
                    F = json.loads(z.read(n))["features"]; out[n] = [{**{k: v for k, v in q["properties"].items() if v not in (None, "")}, "xy": (q["geometry"] or {}).get("coordinates")} for q in F]
        elif f.endswith(".csv"): out[f] = list(csv.DictReader(io.StringIO(get(u).decode("utf-8-sig", "replace"))))
        elif f.endswith(".sqlite") and "od" not in f:
            open("/tmp/x.sqlite", "wb").write(get(u)); c = sqlite3.connect("/tmp/x.sqlite"); c.row_factory = sqlite3.Row
            for (t,) in c.execute("select name from sqlite_master where type='table'").fetchall():
                if any(w in t for w in ("spatial", "geometry", "sqlite", "views", "vector", "idx")): continue
                out[f + ":" + t] = [{k: (v if not isinstance(v, bytes) else None) for k, v in dict(q).items()} for q in c.execute(f'select * from "{t}"')]
        elif "datastore/dump" in u and ("3af02895" in u or "f2350d2d" in u): out[u[-36:]] = list(csv.DictReader(io.StringIO(get(u).decode("utf-8-sig", "replace"))))
    except Exception as e: print("@@E", f, repr(e)[:150])
for k, v in out.items(): print("@@K", k, len(v), json.dumps(v[0] if v else {}, ensure_ascii=False)[:500])
b = base64.b64encode(gzip.compress(json.dumps(out, ensure_ascii=False, default=str).encode())).decode()
for i in range(0, len(b), 3000): print("@@B " + b[i:i + 3000])
