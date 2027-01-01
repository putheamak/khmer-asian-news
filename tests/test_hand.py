"""Summaries written by Claude once a day (Mak, 1 Jan 2027)."""
import json
from datetime import datetime, timedelta, timezone

from khmerasian import hand
from khmerasian.common import load_config

NOW = datetime.now(timezone.utc)


def story(key="k1", outlets=2, **x):
    refs = [{"source": n, "title": "Philippines raises duty on imported rice to 20% from 15%", "link": f"https://{n}.com/{key}", "summary": ""} for n in ("A", "B", "C")[:outlets]]
    return {"key": key, "title": refs[0]["title"], "outlets": outlets, "refs": refs, "topics": ["economy"], "countries": ["philippines"],
            "sensitive": False, "latest": (NOW - timedelta(hours=3)).isoformat(), **x}


GOOD = {"title_km": "ហ្វីលីពីនដំឡើងពន្ធអង្ករនាំចូលដល់ ២០%", "title_en": "Philippines Raises Rice Duty to 20%",
        "brief_km": "ហ្វីលីពីនដំឡើងពន្ធអង្ករនាំចូល។ ពន្ធថ្មីគឺ ២០%។ ពន្ធចាស់គឺ ១៥%។",
        "brief_en": "The Philippines raises the duty on imported rice. The new duty is 20%. The old duty was 15%.", "photo_words": "rice market"}


def setup(tmp_path, monkeypatch, pool):
    (tmp_path / "data").mkdir()
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(hand, "DATA", tmp_path / "data")
    monkeypatch.setattr(hand, "FILE", tmp_path / "data" / "hand_briefs.json")
    monkeypatch.setattr("khmerasian.radar.RADAR", tmp_path / "data" / "radar.json")
    (tmp_path / "data" / "radar.json").write_text(json.dumps({"updated": NOW.isoformat(), "pool": pool}))
    return load_config()


def test_only_stories_that_meet_maks_bar_wait(tmp_path, monkeypatch):
    cfg = setup(tmp_path, monkeypatch, [story("ok"), story("one", 1), story("army", sensitive=True), story("old", latest=(NOW - timedelta(hours=30)).isoformat()),
                                        story("kh2", countries=["cambodia"]), story("kh3", 3, countries=["cambodia"])])
    assert [s["key"] for s in hand.waiting(cfg)] == ["ok", "kh3"]


def test_a_wrong_number_is_refused_and_nothing_is_saved(tmp_path, monkeypatch):
    cfg = setup(tmp_path, monkeypatch, [story("k1"), story("k2")])
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"k1": GOOD, "k2": {**GOOD, "brief_en": GOOD["brief_en"].replace("20%", "27%")}}))
    assert hand.save(cfg, str(f)) == 1 and not hand.FILE.exists()
    f.write_text(json.dumps({"k1": GOOD}))
    assert hand.save(cfg, str(f)) == 0 and hand.waiting(cfg)[0]["key"] == "k2"


def test_written_summary_is_used_and_never_replaces_one(tmp_path, monkeypatch):
    cfg = setup(tmp_path, monkeypatch, [story("k1")])
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"k1": {**GOOD, "read": [{"source": "D", "title": "t", "link": "https://d.com/1", "text": "x"}]}}))
    hand.save(cfg, str(f))
    a, b = story("k1"), {**story("k1"), "brief_km": "មាន"}
    assert hand.apply([a, b], []) == 1
    assert a["ai"] == "claude" and a["checked"] and a["outlets"] == 3 and b["brief_km"] == "មាន"


def test_the_publishing_run_sends_mak_a_message(monkeypatch):
    """1 Jan: the run stopped at its last step because only the rehearsal without a message had been tried."""
    from khmerasian import radar
    sent = []
    monkeypatch.setattr("khmerasian.telegram.send_message", lambda t: sent.append(t) or True)
    monkeypatch.setattr(radar, "publish", lambda data, cfg, only_hand=False: {"new": 2, "report": []})
    radar.run_hand(load_config(), send=True)
    assert sent and "2 stories written by Claude" in sent[0]


def test_a_story_mak_ordered_is_offered_with_its_video(tmp_path, monkeypatch):
    """1 Jan, 18:40: the song chart. No news outlet reports it; only his own orders may do that."""
    cfg = setup(tmp_path, monkeypatch, [])
    f = tmp_path / "x.json"
    own = {"topics": ["people"], "countries": ["cambodia"], "refs": story("z", 1)["refs"], "media": [{"type": "video", "link": "https://www.youtube.com/watch?v=OVB_ywCnidY"}]}
    f.write_text(json.dumps({"song": GOOD}))
    assert hand.save(cfg, str(f)) == 1               # without `own` it is refused like any unknown story
    f.write_text(json.dumps({"song": {**GOOD, "own": own}}))
    assert hand.save(cfg, str(f)) == 0
    s, = hand.own_stories()
    assert s["own"] and s["media"] and hand.apply([s], []) == 1 and s["brief_km"]


def test_song_week_gives_places_per_day():
    st = {"chart_at": "x", "song_chart": {"2027-01-01": ["a", "b"], "2027-01-02": ["c", "a"]}, "videos": {"a": {"title": "A song", "channel": "Ch", "published": "2026-12-31", "views": 9}}}
    t = hand.song_week(st).splitlines()
    assert t[2].startswith("#1 | - 1 | 1 | 1 |") and "not on our page" in t[2] and t[3].startswith("#2 | 1 2 | 1 | 2 |") and "A song" in t[3] and t[4].startswith("out | 2 - |")
