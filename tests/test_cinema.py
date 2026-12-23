"""23 Dec (Mak): modern films instead of old Hollywood — random, new every night — and the private cinema programme."""
from datetime import datetime, timezone

import yaml

from khmerasian import cinema as C, watch as W

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
CH = {c["name"]: c for c in CFG["watch"]["cinema"]["channels"]}
NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)


def F(i, ch, genre="action", minutes=90):
    c = CH[ch]
    return {"id": i, "title": i, "channel": ch, "kind": "film", "khmer_made": bool(c.get("khmer_made")), "genre": genre, "minutes": minutes, "audio": c["audio"], "age": 13}


S, T, Y = "Sastra Film", "WeTV Movie (Tencent)", "Youku Movie"
FILMS = [F(f"w{i}", T) for i in range(9)] + [F(f"y{i}", Y) for i in range(9)] + [F(f"s{i}", S, "") for i in range(9)] + [F("h1", S, "horror"), F("h2", S, "horror")]
SER = [{"kind": "series", "id": f"p{i}", "title": f"P{i}", "channel": "c", "khmer_made": i == 0, "start": 2, "episodes": [{"n": 1, "id": f"p{i}"}, {"n": 2, "id": f"p{i}b"}]} for i in range(3)]


def test_names():
    n = C.film_name
    assert n("4K MULTISUB【狼蛇行动 Operation: Wolf Snake】夺密芯片 | YOUKU MOVIE") == "Operation: Wolf Snake"
    assert n("【Multi Sub】《寻龙诀：生死门 / The Lost Legend》鬼吹灯") == "The Lost Legend"
    assert n("【Multi Sub】《欢天喜地天蓬传》/ Joyful God 宋晓峰版") == "Joyful God"
    assert n("Full Movie - ភាពយន្តជីវិត « តាសុីក្លូ » | Sastra Film") == "តាសុីក្លូ"
    assert n("【狙击英雄】志愿军神枪手") == ""                         # no name our readers could read


def test_filters():
    v = lambda **k: {"id": "x", "snippet": {"title": k.get("title", "【Multi Sub】《A / Good Film》"), "publishedAt": k.get("at", "2026-11-01T00:00:00Z")}, "status": {"embeddable": k.get("emb", True)},  # noqa: E731
                     "contentDetails": {"duration": k.get("d", "PT1H30M"), "regionRestriction": {"blocked": k.get("bl", [])}}, "statistics": {"viewCount": k.get("n", "90000")}}
    ok = lambda **k: C.fits(v(**k), CH[T], CFG, NOW)  # noqa: E731
    assert ok()
    assert not ok(d="PT20M") and not ok(bl=["KH"]) and not ok(emb=False) and not ok(n="10")
    assert not ok(at="2026-12-22T00:00:00Z") and not ok(title="【Multi Sub】《抗日 / War Film》")


def test_programme_same_all_day_no_film_twice_horror_only_weekend_last():
    for d in range(1, 29):
        day = f"2027-01-{d:02d}"
        a = C.build_day(day, SER, [], FILMS, set(), {"p0b": 45}, "19:00")
        assert a == C.build_day(day, SER, [], FILMS, set(), {"p0b": 45}, "19:00")
        ids = [s["id"] for h in a["halls"] for s in h["shows"] if s["kind"] == "film"]
        assert len(ids) == len(set(ids)) and 6 <= sum(len(h["shows"]) for h in a["halls"]) <= 9
        hor = [(h["id"], i, len(h["shows"])) for h in a["halls"] for i, s in enumerate(h["shows"]) if s["genre"] == "horror"]
        assert all(datetime.fromisoformat(day).weekday() in (4, 5) and h == "khmer" and i == n - 1 for h, i, n in hor)
        assert a["halls"][0]["shows"][0]["ep"] == 2                      # tonight's new episode


def test_start_times_leave_room():
    assert C.add_time("19:00", 93) == "20:45" and C.add_time("23:30", 90) == "01:10"


def test_pin_ends_after_its_last_night():
    st = {"TVB Cambodia|t": {"channel": "TVB Cambodia", "title": "Tiger Cubs", "total": 13, "episodes": {"1": {"id": "a", "title": "Tiger Cubs 01/13"}, "2": {"id": "b", "title": "x"}, "3": {"id": "c", "title": "x"}}}}
    cfg = {"watch": dict(CFG["watch"], check_playable=False)}
    assert W.series_picks(cfg, st, set(), "2026-12-23")[0]["pinned"] is True
    assert W.series_picks(cfg, st, set(), "2026-12-24")[0]["pinned"] is False


def test_random_but_every_channel_gets_nights():
    import random
    used, seen = set(), []
    for i in range(20):
        f = C.draw(FILMS, used, random.Random(i)); used.add(f["id"]); seen.append(f["channel"])
    assert len(used) == 20 and {S, T, Y} == set(seen)


def test_series_moves_one_episode_a_night():
    p = {"title": "X", "id": "a", "start": 1, "channel": "c", "episodes": [{"n": n, "id": f"e{n}"} for n in range(1, 6)]}
    assert C.tonight_ep(p, ["2026-12-21", "2026-12-22", "2026-12-23"], "2026-12-23") == 3
    assert C.tonight_ep(dict(p, start=5), ["2026-12-23"], "2026-12-23") == 5 and C.tonight_ep(dict(p, pinned=True), [], "2026-12-23") == 5
    assert C.series_show(dict(p, cine_ep=3), {}, False)["ep"] == 4 and C.series_show(dict(p, cine_ep=5), {}, False)["ep"] is None
