"""Trips — «ផែនការដំណើរ» (Mak, 14 Dec 2026): a route line from start to destination with suggested check points
along the way (fuel, café, food, stay, community homestay, market, places to see, shops, leisure).

Data: roads and places from OpenStreetMap (free, reusable with credit: © OpenStreetMap contributors, ODbL).
Nothing is invented: every place comes from OpenStreetMap or from Mak's own list (trips.yaml "add"), and readers see
"not yet checked" until the editor taps ✓ on the site.

Writes docs/trips.json (the list of routes, small) and docs/trips/<id>.json (one route: line + places) so the site
only downloads a route when a reader opens it.

Run: python -m khmerasian.trips   (the "Trips" workflow, weekly + on demand)
"""
from __future__ import annotations

import json
import logging
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

log = logging.getLogger("trips")
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
UA = {"User-Agent": "KhmerAsianNews-Trips/1.0 (github.com/putheamak/khmer-asian-news)"}
OSRM = "https://router.project-osrm.org/route/v1/driving/"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]

CATS = ("fuel", "cafe", "food", "stay", "homestay", "market", "sight", "shop", "leisure")
HOMESTAY = re.compile(r"home\s*-?\s*stay|ផ្ទះស្នាក់នៅ|ផ្ទះសំណាក់សហគមន៍|community", re.I)


def category(tags: dict) -> str | None:
    """Which kind of check point an OpenStreetMap place is (None = not one we suggest)."""
    a, t, s, le = tags.get("amenity"), tags.get("tourism"), tags.get("shop"), tags.get("leisure")
    name = " ".join(str(tags.get(k, "")) for k in ("name", "name:en", "name:km"))
    if a == "fuel":
        return "fuel"
    if a == "cafe":
        return "cafe"
    if a in ("restaurant", "fast_food", "food_court"):
        return "food"
    if a == "marketplace":
        return "market"
    if t in ("guest_house", "hostel", "chalet") and (tags.get("guest_house") == "homestay" or HOMESTAY.search(name)):
        return "homestay"
    if t in ("hotel", "guest_house", "hostel", "motel", "chalet") or le == "resort":
        return "stay"
    if t in ("attraction", "viewpoint", "museum", "artwork") or tags.get("historic") or \
            tags.get("natural") in ("waterfall", "beach", "cave_entrance", "peak", "hot_spring"):
        return "sight"
    if s in ("supermarket", "mall", "convenience", "gift", "souvenir", "department_store", "bakery"):
        return "shop"
    if le in ("park", "water_park") or t in ("theme_park", "zoo", "camp_site", "picnic_site"):
        return "leisure"
    return None


# ---------- geometry (plain Python, no extra packages) ----------

def haversine(a, b) -> float:
    """Metres between two (lat, lon) points."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def simplify(pts: list, tol: float = 0.0008) -> list:
    """Douglas-Peucker on (lat, lon) degrees — keeps the road's shape with far fewer points."""
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (y1, x1), (y2, x2) = pts[i], pts[j]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-12
        far, k = -1.0, -1
        for m in range(i + 1, j):
            d = abs(dy * (pts[m][1] - x1) - dx * (pts[m][0] - y1)) / n
            if d > far:
                far, k = d, m
        if far > tol and k > 0:
            keep[k] = True
            stack += [(i, k), (k, j)]
    return [p for p, f in zip(pts, keep) if f]


def along(line: list, p) -> tuple[float, float]:
    """(km from the start along the line, metres off the line) for a point — nearest point on the nearest segment."""
    cum, best = 0.0, (float("inf"), 0.0)
    lat0 = math.radians(p[0])
    kx, ky = 111320 * math.cos(lat0), 110540          # metres per degree, local flat approximation
    for (a, b) in zip(line, line[1:]):
        ax, ay, bx, by = a[1] * kx, a[0] * ky, b[1] * kx, b[0] * ky
        px, py = p[1] * kx, p[0] * ky
        vx, vy = bx - ax, by - ay
        seg2 = vx * vx + vy * vy
        t = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / seg2))
        d = math.hypot(px - (ax + t * vx), py - (ay + t * vy))
        seg = math.sqrt(seg2)
        if d < best[0]:
            best = (d, cum + t * seg)
        cum += seg
    return round(best[1] / 1000, 1), round(best[0])


# ---------- choosing the check points ----------

def score(pl: dict) -> float:
    """Better suggestions first: a Khmer/English name, opening hours, a phone/website, close to the road."""
    s = 0.0
    s += 2 if pl.get("name_km") else 0
    s += 1 if pl.get("name_en") else 0
    s += 1 if pl.get("hours") else 0
    s += 1 if pl.get("phone") or pl.get("web") else 0
    s += 1 if pl.get("brand") else 0
    s -= pl.get("off", 0) / 1000
    return s


def pick(places: list, bucket_km: float = 20, per_bucket: int = 3, max_places: int = 350) -> list:
    """Spread the suggestions along the whole road: per stretch of road, the best few of each kind."""
    groups: dict = {}
    for pl in places:
        groups.setdefault((int(pl["km"] // bucket_km), pl["cat"]), []).append(pl)
    out = []
    for (_, cat), g in groups.items():
        g.sort(key=score, reverse=True)
        out += g[: per_bucket * (2 if cat == "sight" else 1)]
    out.sort(key=lambda x: (-score(x)))
    out = out[:max_places]
    out.sort(key=lambda x: (x["km"], x["cat"]))
    return out


def place_of(el: dict, line: list, radius: float) -> dict | None:
    tags = el.get("tags") or {}
    cat = category(tags)
    if not cat:
        return None
    lat = el.get("lat", (el.get("center") or {}).get("lat"))
    lon = el.get("lon", (el.get("center") or {}).get("lon"))
    if lat is None or lon is None:
        return None
    name, km_name, en = tags.get("name", ""), tags.get("name:km", ""), tags.get("name:en", "")
    if not km_name and re.search(r"[ក-៿]", name):
        km_name = name
    if not en and name and not re.search(r"[ក-៿]", name):
        en = name
    if en and re.search(r"[ក-៿]", en):     # a Khmer name in the English field belongs in the Khmer one
        km_name, en = km_name or en, ""
    brand = tags.get("brand") or tags.get("operator") or ""
    if not (km_name or en):
        if cat != "fuel" or not brand:
            return None                                # unnamed places are no help to a traveller
        en = brand
    km, off = along(line, (lat, lon))
    if off > radius:
        return None
    pl = {"id": el["type"][0] + str(el["id"]), "cat": cat, "name_km": km_name, "name_en": en, "lat": round(lat, 5),
          "lon": round(lon, 5), "km": km, "off": off}
    for k, src in (("hours", "opening_hours"), ("phone", "phone"), ("web", "website"), ("brand", "brand")):
        v = tags.get(src) or (tags.get("contact:" + src) if src in ("phone", "website") else None)
        if v:
            pl[k] = str(v)[:120]
    return pl


# ---------- fetching (OpenStreetMap services) ----------

def road(points: list, get=requests.get) -> dict:
    """The driving line through the points (OSRM on OpenStreetMap roads)."""
    coords = ";".join(f"{p['lon']},{p['lat']}" for p in points)
    r = get(OSRM + coords, params={"overview": "full", "geometries": "geojson", "steps": "true"}, headers=UA, timeout=60)
    r.raise_for_status()
    rt = r.json()["routes"][0]
    return {"line": [(c[1], c[0]) for c in rt["geometry"]["coordinates"]], "km": round(rt["distance"] / 1000),
            "hours": round(rt["duration"] / 3600, 1), "roads": road_numbers(rt)}


def road_numbers(rt: dict, share: float = 0.08) -> list:
    """The main road numbers of a route (Mak, 14 Dec: show «ផ្លូវជាតិលេខ ៦»): OpenStreetMap 'ref' of each step, kept
    when it carries at least `share` of the distance, in driving order. "NR6", "6", "N6" → "6"; others (e.g. "E1") as is."""
    dist, first, total, i = {}, {}, 0.0, 0
    for leg in rt.get("legs") or []:
        for st in leg.get("steps") or []:
            d = float(st.get("distance") or 0)
            total += d
            for ref in re.split(r"[;,]", str(st.get("ref") or "")):
                ref = ref.strip().upper()
                if not ref:
                    continue
                m = re.fullmatch(r"(?:NR|N|RN|NH|ROAD|RD)?\s*\.?\s*(\d{1,3}[A-Z]?)", ref)
                k = m.group(1) if m else ref
                dist[k] = dist.get(k, 0) + d
                first.setdefault(k, i)
                i += 1
    keep = [k for k, d in dist.items() if total and d / total >= share and not k.startswith("AH")]
    keep = sorted(keep, key=lambda k: -dist[k])[:4]     # the main roads only (at most 4), in driving order
    return sorted(keep, key=lambda k: first[k])


def overpass_query(line: list, radius: int) -> str:
    """Places within `radius` m of the road — Overpass 'around' a line."""
    pts = simplify(line, 0.01)                         # ~1 km: enough for 'around' with a 2 km radius
    if len(pts) > 400:
        pts = pts[:: math.ceil(len(pts) / 400)] + [pts[-1]]
    ar = f"around:{radius}," + ",".join(f"{la:.4f},{lo:.4f}" for la, lo in pts)
    return f"""[out:json][timeout:120];
(
 nwr({ar})[amenity~"^(fuel|cafe|restaurant|fast_food|food_court|marketplace)$"];
 nwr({ar})[tourism~"^(hotel|guest_house|hostel|motel|chalet|attraction|viewpoint|museum|artwork|theme_park|zoo|camp_site|picnic_site)$"];
 nwr({ar})[historic][name];
 nwr({ar})[natural~"^(waterfall|beach|cave_entrance|peak|hot_spring)$"][name];
 nwr({ar})[shop~"^(supermarket|mall|convenience|gift|souvenir|department_store|bakery)$"];
 nwr({ar})[leisure~"^(park|water_park|resort)$"][name];
);
out center tags;"""


def overpass(q: str, post=requests.post) -> list:
    last = None
    for url in OVERPASS:
        for wait in (0, 15):
            time.sleep(wait)
            try:
                r = post(url, data={"data": q}, headers=UA, timeout=150)
                if r.status_code == 200:
                    return r.json().get("elements", [])
                last = f"{url} HTTP {r.status_code}"
            except Exception as e:                     # noqa: BLE001 — try the next mirror
                last = f"{url} {e}"
    raise RuntimeError(f"OpenStreetMap places not reachable: {last}")


# ---------- one route / all routes ----------

def build_route(rt: dict, cfg: dict, get=requests.get, post=requests.post, prev: dict | None = None) -> dict:
    rd = road(rt["points"], get)
    full = rd["line"]
    line = simplify(full, 0.0008)
    radius = int(cfg.get("radius_m", 2000))
    seen, cands, note = set(), [], ""
    try:
        els = overpass(overpass_query(full, radius), post)
        if not els:                                    # a real road always has places: empty = busy service
            raise RuntimeError("empty answer from the places service")
    except Exception:                                  # noqa: BLE001 — busy free service: keep last run's places
        if not prev or not prev.get("places"):
            raise
        els, note = None, "places from the last run"
    if els is None:
        places = [p for p in prev["places"] if not p.get("mine")]
        cands = places
    else:
        for el in els:
            pl = place_of(el, line, radius)
            if pl and pl["id"] not in seen:
                seen.add(pl["id"])
                cands.append(pl)
        skip = float(cfg.get("start_skip_km", 8))     # still inside the start city: travellers want stops ON the way
        cands = [c for c in cands if c["km"] >= skip]
        places = pick(cands, float(cfg.get("bucket_km", 20)), int(cfg.get("per_bucket", 3)), int(cfg.get("max_places", 350)))
    for i, a in enumerate(rt.get("add") or []):        # Mak's own places: always shown, already checked
        km, off = along(line, (a["lat"], a["lon"]))
        places.append({"id": f"m-{rt['id']}-{i}", "cat": a.get("cat", "sight"), "name_km": a.get("name_km", ""),
                       "name_en": a.get("name_en", ""), "lat": a["lat"], "lon": a["lon"], "km": km, "off": off,
                       "mine": True, **{k: a[k] for k in ("hours", "phone", "web", "note_km", "note_en", "videos") if a.get(k)}})
    places.sort(key=lambda x: x["km"])
    counts = {c: sum(1 for p in places if p["cat"] == c) for c in CATS}
    roads = [str(x) for x in (rt.get("roads") or rd["roads"])]      # trips.yaml "roads" wins over the map's numbers
    return {"id": rt["id"], "name_km": rt["name_km"], "name_en": rt["name_en"], "points": rt["points"], "km": rd["km"],
            "hours": rd["hours"], "roads": roads, "line": [[round(a, 5), round(b, 5)] for a, b in line], "places": places,
            "counts": counts, "videos": rt.get("videos") or [], "found": len(cands), "note": note}


def run(cfg_path: Path = ROOT / "trips.yaml", docs: Path = DOCS, get=requests.get, post=requests.post) -> dict:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    out_dir = docs / "trips"
    out_dir.mkdir(parents=True, exist_ok=True)
    old = {}
    try:
        old = {r["id"]: r for r in json.loads((docs / "trips.json").read_text(encoding="utf-8")).get("routes", [])}
    except Exception:                                  # noqa: BLE001 — first run
        pass
    index, report, done = [], [], {}
    live = get is requests.get
    todo = list(cfg.get("routes") or [])
    for rnd in (0, 1):                                 # a second try for routes the busy free service refused
        if rnd:
            todo = [rt for rt in todo if rt["id"] not in done]
            if not todo:
                break
            time.sleep(90 if live else 0)
        for rt in todo:
            try:
                prev = None
                try:
                    prev = json.loads((out_dir / f"{rt['id']}.json").read_text(encoding="utf-8"))
                except Exception:                      # noqa: BLE001 — first run of this route
                    pass
                done[rt["id"]] = build_route(rt, cfg, get, post, prev)
            except Exception as e:                     # noqa: BLE001
                if rnd:
                    done[rt["id"]] = e
            time.sleep(20 if live else 0)              # be gentle with the free services
    for rt in cfg.get("routes") or []:
        try:
            r = done.get(rt["id"])
            if r is None or isinstance(r, Exception):
                raise r or RuntimeError("not built")
            (out_dir / f"{r['id']}.json").write_text(json.dumps({k: v for k, v in r.items() if k not in ("found", "note")},
                                                                ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            report.append(f"✅ {rt['name_en']}: {r['km']} km, roads {', '.join(r['roads']) or '-'}, {len(r['places'])} places"
                          + (f" ({r['note']})" if r["note"] else f" (of {r['found']} found)"))
            index.append({k: r[k] for k in ("id", "name_km", "name_en", "km", "hours", "counts", "roads")} | {"points": r["points"]})
        except Exception as e:                         # noqa: BLE001 — keep the last good copy of this route
            report.append(f"⚠️ {rt['name_en']}: {e} — kept the previous version")
            if rt["id"] in old:
                index.append(old[rt["id"]])
    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "credit": "© OpenStreetMap contributors (ODbL)", "routes": index}
    (docs / "trips.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"routes": index, "report": report}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    res = run()
    print("\n".join(res["report"]))
