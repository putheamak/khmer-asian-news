"""Bayon (12 Dec): channel feed → videos, topics, filters, library and the site file."""
import json

import yaml

from khmerasian import bayon

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
<title>Test</title>
%s
</feed>"""
ENTRY = """<entry><id>yt:video:%(id)s</id><yt:videoId>%(id)s</yt:videoId><title>%(title)s</title>
<link rel="alternate" href="https://www.youtube.com/watch?v=%(id)s"/><published>%(pub)s</published>
<media:group><media:title>%(title)s</media:title><media:description>%(desc)s</media:description>
<media:community><media:statistics views="%(views)s"/></media:community></media:group></entry>"""


def feed(*entries):
    return FEED % "".join(ENTRY % dict({"desc": "", "views": "1000", "pub": "2026-12-01T00:00:00+00:00"}, **e) for e in entries)


def cfg():
    return yaml.safe_load(open("config.yaml"))["bayon"]


def test_topics_and_filters():
    c = cfg()
    ch = {"name": "X", "tier": "B", "lang": "km", "topic": "science"}
    vids = bayon.parse_channel(ch, feed(
        {"id": "aaaaaaaaaaa", "title": "តើភពព្រះអង្គារ មានទឹកឬទេ?"},                    # space (Khmer)
        {"id": "bbbbbbbbbbb", "title": "How robots and AI drones are built"},           # tech
        {"id": "ccccccccccc", "title": "The flat earth conspiracy explained"},          # skipped
        {"id": "ddddddddddd", "title": "Ancient city, AI generated animation"},         # AI-made: skipped
        {"id": "eeeeeeeeeee", "title": "She said the rain started"},                    # 'ai'/'star' not whole words → channel topic
    ), c)
    by = {v["id"]: v for v in vids}
    assert by["aaaaaaaaaaa"]["topic"] == "space" and by["aaaaaaaaaaa"]["lang"] == "km"
    assert by["bbbbbbbbbbb"]["topic"] == "tech" and by["bbbbbbbbbbb"]["lang"] == "km"   # the channel's language
    assert "ccccccccccc" not in by and "ddddddddddd" not in by
    assert by["eeeeeeeeeee"]["topic"] == "science"


def test_sport_knowledge_only():
    c = cfg()
    ch = {"name": "S", "tier": "A", "lang": "en", "topic": "sport"}
    vids = bayon.parse_channel(ch, feed({"id": "fffffffffff", "title": "The science of sport: why sprinters lean"},
                                        {"id": "ggggggggggg", "title": "Highlights: Cambodia vs Laos"}), c)
    assert [v["id"] for v in vids] == ["fffffffffff"]


def test_run_writes_library_and_site(tmp_path, monkeypatch):
    monkeypatch.setattr(bayon, "OUT", tmp_path / "bayon.json")
    monkeypatch.setattr(bayon, "STATE", tmp_path / "state.json")
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    c = {"bayon": dict(cfg(), channels=[{"name": "NASA", "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx", "tier": "A", "lang": "en", "topic": "space"},
                                       {"name": "K", "channel_id": "UCyyyyyyyyyyyyyyyyyyyyyy", "tier": "B", "lang": "km", "topic": "space"}])}
    feeds = {"UCxxxxxxxxxxxxxxxxxxxxxx": feed({"id": "nasa0000001", "title": "Webb telescope sees a new galaxy", "views": "90000"},
                                             {"id": "nasa0000002", "title": "Moon mission update", "views": "10"}),
             "UCyyyyyyyyyyyyyyyyyyyyyy": feed({"id": "khm00000001", "title": "ផែនដីកកើតដោយរបៀបណា?", "views": "5000"})}
    out = bayon.run(c, fetch=lambda cid: feeds[cid], playable=lambda v: v != "nasa0000002", short=lambda v: v.startswith("khm"))
    ids = [v["id"] for v in out["videos"]]
    assert set(ids) == {"nasa0000001", "khm00000001"}           # not playable → left out
    assert out["videos"][0]["tier"] == "A"                        # trusted first
    k = next(v for v in out["videos"] if v["id"] == "khm00000001")
    assert k["short"] is True and k["lang"] == "km" and k["tier"] == "B"
    # a second run keeps the library (no double entries) and does not check old videos again
    out2 = bayon.run(c, fetch=lambda cid: feeds[cid], playable=lambda v: (_ for _ in ()).throw(AssertionError("checked again")) if v != "nasa0000002" else False)
    assert sorted(v["id"] for v in out2["videos"]) == sorted(ids)
    assert json.loads((tmp_path / "bayon.json").read_text())["videos"]


def test_news_channel_gives_only_knowledge():
    """RFI Khmer (12 Dec): only videos whose titles match a knowledge topic; never its news programmes or politics."""
    c = cfg()
    ch = {"name": "RFI", "tier": "A", "lang": "km", "topic": "science", "only_topic_words": True}
    vids = bayon.parse_channel(ch, feed({"id": "rfi00000001", "title": "តើពិតជាអាចមានមនុស្សក្រៅភពមែនឬ? អវកាស"},
                                        {"id": "rfi00000002", "title": "ការផ្សាយកម្មវិធីព័ត៌មានប្រចាំថ្ងៃរបស់វិទ្យុបារាំងអន្តរជាតិ RFI"},
                                        {"id": "rfi00000003", "title": "លោក ហ៊ុន សែន ណែនាំសមាជិកបក្ស"}), c)
    assert [v["id"] for v in vids] == ["rfi00000001"]


def test_playlist_videos_are_tier_a(tmp_path, monkeypatch):
    """A playlist the editor chose (RFI's science series): all its videos go live even though the channel is tier B."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "o.json")
    monkeypatch.setattr(bayon, "STATE", tmp_path / "s.json")
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    monkeypatch.setattr(bayon, "api_details", lambda ids: {})
    pl = feed({"id": "plist000001", "title": "ការកកើតភពផែនដី"}, {"id": "plist000002", "title": "អាថ៌កំបាំងនៃពណ៌ឥន្ទធនូ"})
    monkeypatch.setattr(bayon, "api_feed", lambda cid, pages=1, playlist=None: pl if playlist else feed({"id": "news0000001", "title": "ប្រធានាធិបតី ថ្លែងពីសង្គ្រាម"}))
    c = {"bayon": dict(cfg(), channels=[{"name": "RFI", "channel_id": "UCzzzzzzzzzzzzzzzzzzzzzz", "tier": "B", "lang": "km", "topic": "science",
                                         "only_topic_words": True, "topics": ["space", "science"], "playlists": ["https://www.youtube.com/playlist?list=PLabc"]}])}
    out = bayon.run(c, playable=lambda v: True, short=lambda v: False)
    got = {v["id"]: v for v in out["videos"]}
    assert set(got) == {"plist000001", "plist000002"} and all(v["tier"] == "A" for v in got.values())


def test_b_videos_keep_their_room(tmp_path, monkeypatch):
    """16 Dec: many strong English videos must never push Khmer videos off the site (or out of the library)."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "bayon.json")
    monkeypatch.setattr(bayon, "STATE", tmp_path / "state.json")
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    c = {"bayon": dict(cfg(), site_max=5, site_max_km=2, library_max=6, library_max_km=3, per_channel=100, per_channel_topic=100,
                       channels=[{"name": "A", "channel_id": "UCaaaaaaaaaaaaaaaaaaaaaa", "tier": "A", "lang": "en", "topic": "space"},
                                 {"name": "K", "channel_id": "UCkkkkkkkkkkkkkkkkkkkkkk", "tier": "B", "lang": "km", "topic": "space"}])}
    feeds = {"UCaaaaaaaaaaaaaaaaaaaaaa": feed(*[{"id": f"aaaaaaaaa{i:02d}", "title": "Galaxy telescope", "views": "900000"} for i in range(10)]),
             "UCkkkkkkkkkkkkkkkkkkkkkk": feed(*[{"id": f"kkkkkkkkk{i:02d}", "title": "អវកាស", "views": "10"} for i in range(4)])}
    out = bayon.run(c, fetch=lambda cid: feeds[cid], playable=lambda v: True, short=lambda v: False)
    tiers = [v["tier"] for v in out["videos"]]
    assert len(tiers) == 5 and tiers.count("B") == 2 and tiers.count("A") == 3
    lib = json.loads((tmp_path / "state.json").read_text())["videos"]
    assert sum(1 for v in lib.values() if v["tier"] == "B") == 3 and sum(1 for v in lib.values() if v["tier"] == "A") == 6


def test_every_topic_gets_room(tmp_path, monkeypatch):
    """16 Dec: a topic with weaker videos (sport knowledge) still gets its best `topic_min` on the site."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "bayon.json")
    monkeypatch.setattr(bayon, "STATE", tmp_path / "state.json")
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    c = {"bayon": dict(cfg(), site_max=4, site_max_km=0, topic_min=1, per_channel=100, per_channel_topic=100,
                       channels=[{"name": "S", "channel_id": "UCssssssssssssssssssssss", "tier": "A", "lang": "en", "topic": "space", "topics": ["space"]},
                                 {"name": "O", "channel_id": "UCoooooooooooooooooooooo", "tier": "B", "lang": "en", "topic": "sport", "topics": ["sport"]}])}
    feeds = {"UCssssssssssssssssssssss": feed(*[{"id": f"sssssssss{i:02d}", "title": "Galaxy telescope", "views": "900000"} for i in range(6)]),
             "UCoooooooooooooooooooooo": feed({"id": "ooooooooo01", "title": "The science of sport: why sprinters lean", "views": "5"})}
    out = bayon.run(c, fetch=lambda cid: feeds[cid], playable=lambda v: True, short=lambda v: False)
    assert len(out["videos"]) == 4 and any(v["topic"] == "sport" for v in out["videos"])
