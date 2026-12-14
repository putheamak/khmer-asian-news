"""Trips (14 Dec): places along a route come from OpenStreetMap only, spread along the road, nothing invented."""
from pathlib import Path

import yaml

from khmerasian import trips as T

LINE = [(11.55, 104.92), (11.80, 104.90), (12.10, 104.85), (12.40, 104.80)]   # ~95 km going north


def test_category():
    assert T.category({"amenity": "fuel"}) == "fuel"
    assert T.category({"amenity": "cafe"}) == "cafe"
    assert T.category({"tourism": "guest_house", "name": "Chi Phat Community Homestay"}) == "homestay"
    assert T.category({"tourism": "guest_house", "name": "Sunrise Guesthouse"}) == "stay"
    assert T.category({"historic": "archaeological_site", "name": "Prasat"}) == "sight"
    assert T.category({"amenity": "marketplace"}) == "market"
    assert T.category({"amenity": "bank"}) is None


def test_along_and_off():
    km, off = T.along(LINE, (11.80, 104.91))
    assert 25 < km < 30 and 900 < off < 1200


def test_place_of_needs_a_name_and_stays_near_the_road():
    near = {"type": "node", "id": 1, "lat": 11.80, "lon": 104.905, "tags": {"amenity": "cafe", "name": "កាហ្វេ ភ្នំ", "opening_hours": "06:00-18:00"}}
    p = T.place_of(near, LINE, 2000)
    assert p["id"] == "n1" and p["cat"] == "cafe" and p["name_km"] == "កាហ្វេ ភ្នំ" and p["hours"] == "06:00-18:00"
    assert T.place_of({**near, "tags": {"amenity": "cafe"}}, LINE, 2000) is None                    # no name
    assert T.place_of({**near, "lon": 105.2}, LINE, 2000) is None                                    # far off the road
    fuel = T.place_of({"type": "node", "id": 2, "lat": 11.8, "lon": 104.9, "tags": {"amenity": "fuel", "brand": "PTT"}}, LINE, 2000)
    assert fuel["name_en"] == "PTT"


def test_pick_spreads_along_the_road():
    many = [{"id": f"n{i}", "cat": "cafe", "name_en": f"C{i}", "km": i * 0.5, "off": 100} for i in range(100)]
    out = T.pick(many, bucket_km=20, per_bucket=3)
    assert len(out) == 9                                   # 50 km → 3 stretches × 3
    assert [p["km"] for p in out] == sorted(p["km"] for p in out)


class R:
    def __init__(self, j, code=200): self._j, self.status_code = j, code
    def json(self): return self._j
    def raise_for_status(self): pass


def test_run_writes_index_and_route_files(tmp_path):
    cfg = {"radius_m": 2000, "routes": [{"id": "t1", "name_km": "ក → ខ", "name_en": "A → B",
           "points": [{"lat": 11.55, "lon": 104.92}, {"lat": 12.40, "lon": 104.80}],
           "add": [{"name_km": "ផ្ទះស្នាក់នៅសហគមន៍", "cat": "homestay", "lat": 12.1, "lon": 104.86}]}]}
    (tmp_path / "trips.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    geo = {"routes": [{"distance": 95000, "duration": 7200, "geometry": {"coordinates": [[b, a] for a, b in LINE]}}]}
    els = {"elements": [{"type": "node", "id": 5, "lat": 12.1, "lon": 104.851, "tags": {"amenity": "fuel", "name": "Tela"}}]}
    res = T.run(tmp_path / "trips.yaml", tmp_path, get=lambda *a, **k: R(geo), post=lambda *a, **k: R(els))
    assert res["routes"][0]["km"] == 95 and res["routes"][0]["counts"]["fuel"] == 1 and res["routes"][0]["counts"]["homestay"] == 1
    import json
    r = json.loads((tmp_path / "trips" / "t1.json").read_text(encoding="utf-8"))
    assert sorted(p["cat"] for p in r["places"]) == ["fuel", "homestay"] and [p for p in r["places"] if p["cat"] == "homestay"][0]["mine"] is True
    assert json.loads((tmp_path / "trips.json").read_text(encoding="utf-8"))["credit"].startswith("© OpenStreetMap")


def test_real_config_is_valid():
    cfg = yaml.safe_load((Path(T.ROOT) / "trips.yaml").read_text(encoding="utf-8"))
    ids = [r["id"] for r in cfg["routes"]]
    assert len(ids) == len(set(ids)) >= 5
    for r in cfg["routes"]:
        assert len(r["points"]) >= 2 and r["name_km"] and r["name_en"]


def test_busy_service_is_tried_again_and_khmer_names_go_to_khmer(tmp_path, monkeypatch):
    cfg = {"routes": [{"id": "t2", "name_km": "ក", "name_en": "A", "points": [{"lat": 11.55, "lon": 104.92}, {"lat": 12.40, "lon": 104.80}]}]}
    (tmp_path / "trips.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    geo = {"routes": [{"distance": 95000, "duration": 7200, "geometry": {"coordinates": [[b, a] for a, b in LINE]}}]}
    calls = []
    def post(*a, **k):
        calls.append(1)
        if len(calls) <= 6:                              # every mirror busy on the first round
            return R({}, 429)
        return R({"elements": [{"type": "node", "id": 9, "lat": 12.1, "lon": 104.851, "tags": {"amenity": "restaurant", "name:en": "បាយសាច់ជ្រូក"}}]})
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    res = T.run(tmp_path / "trips.yaml", tmp_path, get=lambda *a, **k: R(geo), post=post)
    assert res["report"][0].startswith("✅")
    import json
    r = json.loads((tmp_path / "trips" / "t2.json").read_text(encoding="utf-8"))
    assert r["places"][0]["name_km"] == "បាយសាច់ជ្រូក" and r["places"][0]["name_en"] == ""


def test_road_numbers():
    rt = {"legs": [{"steps": [{"distance": 500, "ref": ""}, {"distance": 90000, "ref": "NR6;AH1"}, {"distance": 3000, "ref": "61"},
                              {"distance": 40000, "ref": "6A"}, {"distance": 70000, "ref": "6"}]}]}
    assert T.road_numbers(rt) == ["6", "6A"]


def test_busy_service_keeps_last_places_with_new_road(tmp_path, monkeypatch):
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    cfg = {"routes": [{"id": "t3", "name_km": "ក", "name_en": "A", "roads": ["6"], "points": [{"lat": 11.55, "lon": 104.92}, {"lat": 12.40, "lon": 104.80}]}]}
    (tmp_path / "trips.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (tmp_path / "trips").mkdir()
    old = {"places": [{"id": "n7", "cat": "cafe", "name_en": "Old Cafe", "km": 40, "off": 10, "lat": 11.9, "lon": 104.88}]}
    (tmp_path / "trips" / "t3.json").write_text(__import__("json").dumps(old), encoding="utf-8")
    geo = {"routes": [{"distance": 95000, "duration": 7200, "geometry": {"coordinates": [[b, a] for a, b in LINE]}, "legs": []}]}
    res = T.run(tmp_path / "trips.yaml", tmp_path, get=lambda *a, **k: R(geo), post=lambda *a, **k: R({}, 429))
    assert "last run" in res["report"][0] and res["routes"][0]["roads"] == ["6"] and res["routes"][0]["counts"]["cafe"] == 1


def test_empty_answer_keeps_last_places(tmp_path, monkeypatch):
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    cfg = {"routes": [{"id": "t4", "name_km": "ក", "name_en": "A", "points": [{"lat": 11.55, "lon": 104.92}, {"lat": 12.40, "lon": 104.80}]}]}
    (tmp_path / "trips.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (tmp_path / "trips").mkdir()
    old = {"places": [{"id": "n8", "cat": "fuel", "name_en": "Tela", "km": 40, "off": 10, "lat": 11.9, "lon": 104.88}]}
    (tmp_path / "trips" / "t4.json").write_text(__import__("json").dumps(old), encoding="utf-8")
    geo = {"routes": [{"distance": 95000, "duration": 7200, "geometry": {"coordinates": [[b, a] for a, b in LINE]}, "legs": []}]}
    res = T.run(tmp_path / "trips.yaml", tmp_path, get=lambda *a, **k: R(geo), post=lambda *a, **k: R({"elements": []}))
    assert res["routes"][0]["counts"]["fuel"] == 1 and "last run" in res["report"][0]
