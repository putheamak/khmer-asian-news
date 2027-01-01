"""Bayon (12 Dec): channel feed → videos, topics, filters, library and the site file."""
import json

import pytest
import yaml

from khmerasian import bayon


@pytest.fixture(autouse=True)
def _no_network_no_real_files(tmp_path, monkeypatch):
    """22 Dec: the private Skills file goes to a temp folder, and the YouTube API is never called for real in tests."""
    monkeypatch.setattr(bayon, "LIFE_OUT", tmp_path / "life.json")
    monkeypatch.setattr(bayon, "editor_choices", lambda: None)
    monkeypatch.setattr(bayon, "COURSES_OUT", tmp_path / "courses.json")
    def no_api(path, **q):
        raise RuntimeError("no network in tests")
    monkeypatch.setattr(bayon, "yt_api", no_api)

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


def test_skills_words_never_move_the_public_library():
    """22 Dec (Mak): «ជំនាញ» words only count for skills channels — a NASA 'how to' video stays in space."""
    c = cfg()
    nasa = {"name": "NASA", "tier": "A", "lang": "en", "topic": "space"}
    v = bayon.parse_channel(nasa, feed({"id": "nasa0000009", "title": "How to learn the planets of our solar system"}), c)
    assert v[0]["topic"] == "space" and "priv" not in v[0]
    moeys = {"name": "MoEYS", "tier": "B", "lang": "km", "topic": "skills", "topics": ["skills"], "only_topic_words": True, "private": True}
    got = bayon.parse_channel(moeys, feed({"id": "moeys000001", "title": "មេរៀនគណិតវិទ្យា ថ្នាក់ទី៩ ភាគ១"},
                                         {"id": "moeys000002", "title": "ពិធីបើកសន្និសីទប្រចាំឆ្នាំ របស់ក្រសួង"}), c)
    assert [x["id"] for x in got] == ["moeys000001"] and got[0]["topic"] == "skills" and got[0]["priv"] is True


def test_courses_searches_and_popular_are_private(tmp_path, monkeypatch):
    """22 Dec (Mak): courses (lessons in order), daily skill searches and YouTube's popular list go ONLY to the private
    docs/bayon-skills.json; the public docs/bayon.json does not change; music/news from the popular list are dropped."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "o.json")
    monkeypatch.setattr(bayon, "STATE", tmp_path / "s.json")
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    monkeypatch.setattr(bayon, "api_details", lambda ids: {i: {"secs": 600, "kids": False, "embed": True, "views": 5000, "likes": 300} for i in ids})
    calls = []
    def api(path, **q):
        calls.append(path)
        if path == "playlists":
            return {"items": [{"id": "PLcourse01", "snippet": {"title": "មេរៀនភាសាអង់គ្លេស ថ្នាក់ទី៧"}, "contentDetails": {"itemCount": 3}},
                              {"id": "PLcerem01", "snippet": {"title": "ពិធីផ្សេងៗ"}, "contentDetails": {"itemCount": 30}}]}
        if path == "search":
            return {"items": [{"id": {"videoId": "srch0000001"}, "snippet": {"title": "រៀន Excel ពីដំបូង", "channelTitle": "Teacher", "publishedAt": "2026-12-01T00:00:00Z"}}]}
        if path == "videos":
            return {"items": [
                {"id": "pop00000001", "snippet": {"title": "Learn English: 20 words for the market", "categoryId": "27"}, "statistics": {"viewCount": "90000"}, "status": {"embeddable": True}},
                {"id": "pop00000002", "snippet": {"title": "New song 2026", "categoryId": "10"}, "statistics": {"viewCount": "900000"}},
                {"id": "pop00000003", "snippet": {"title": "My day trip vlog", "categoryId": "22"}, "statistics": {"viewCount": "50000"}}]}
        raise AssertionError(path)
    monkeypatch.setattr(bayon, "yt_api", api)
    lessons = feed({"id": "lesson00001", "title": "មេរៀនទី១"}, {"id": "lesson00002", "title": "មេរៀនទី២"}, {"id": "lesson00003", "title": "មេរៀនទី៣"})
    monkeypatch.setattr(bayon, "api_feed", lambda cid, pages=1, playlist=None: lessons if playlist else feed({"id": "nasa0000001", "title": "Webb telescope galaxy"}))
    c = {"bayon": dict(cfg(), course_review=[], trend_songs=False, cambodia_search=[], channels=[
        {"name": "NASA", "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx", "tier": "A", "lang": "en", "topic": "space"},
        {"name": "MoEYS", "channel_id": "UCmmmmmmmmmmmmmmmmmmmmmm", "tier": "B", "lang": "km", "topic": "skills", "topics": ["skills"],
         "only_topic_words": True, "private": True, "courses": "auto"}])}
    out = bayon.run(c, playable=lambda v: True, short=lambda v: False)
    assert [v["id"] for v in out["videos"]] == ["nasa0000001"]                 # the public file: unchanged
    sk = json.loads((tmp_path / "courses.json").read_text())
    assert [x["id"] for x in sk["courses"]] == ["PLcourse01"]                    # ceremonies are not a course
    assert [l["id"] for l in sk["courses"][0]["lessons"]] == ["lesson00001", "lesson00002", "lesson00003"]   # in order
    assert set(sk) == {"updated", "courses"}
    life = json.loads((tmp_path / "life.json").read_text())
    assert {v["id"]: v.get("r") for v in life["videos"]} == {"srch0000001": 1, "pop00000001": 1}      # found after the release: waits for Mak
    assert [v["id"] for v in life["watching"]["videos"]] == ["pop00000003"]
    # same day again: no second search / popular / courses call (API allowance)
    n = len(calls)
    bayon.run(c, playable=lambda v: True, short=lambda v: False)
    assert len(calls) == n


def test_release_review_and_trending(tmp_path, monkeypatch):
    """27 Dec 14:50 (Mak): what he saw is public; new finds, songs, Cambodia videos and teachers' courses wait (r = 1); remixes, covers, Thai titles never come in."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "o.json"); monkeypatch.setattr(bayon, "STATE", tmp_path / "s.json"); monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    base = {"tier": "B", "lang": "km", "priv": True, "found": "search", "q": "x", "topic": "skills", "pl_topic": "skills", "channel": "T", "cid": "UCt", "published": "2026-12-01T00:00:00Z"}
    old = dict(base, id="seen0000001", title="រៀន Excel &#39;101&#39;", added="2026-12-20T00:00:00+00:00", secs=600, likes=1); gone = dict(old, id="gone0000001"); gone.pop("secs"); joke = dict(old, id="joke0000001")
    (tmp_path / "s.json").write_text(json.dumps({"videos": {v["id"]: v for v in (old, gone, joke)}, "channels": {}}), encoding="utf-8")
    monkeypatch.setattr(bayon, "api_details", lambda ids: {i: {"secs": 240, "kids": False, "embed": True, "views": 5, "likes": 1} for i in ids if i != "gone0000001"})
    monkeypatch.setattr(bayon, "api_feed", lambda cid, pages=1, playlist=None: feed(*[{"id": f"teach00000{i}", "title": f"មេរៀនទី {i}"} for i in (1, 2, 3)]))
    sn = lambda t, ch="Noly Records", d="": {"title": t, "channelTitle": ch, "description": d, "channelId": "UCs", "publishedAt": "2026-12-20T00:00:00Z"}

    def api(path, **q):
        if q.get("chart") and q.get("videoCategoryId") == "10":
            return {"items": [{"id": i, "snippet": x, "contentDetails": {"duration": dur}, "statistics": {"viewCount": "9"}} for i, x, dur in (
                ("song0000001", sn("Noly Records - ខ្លាច [Official Music Video]"), "PT4M"), ("song0000002", sn("បទល្បី Remix 2026"), "PT4M"), ("song0000003", sn("怎麼一晃眼"), "PT4M"),
                ("song0000004", sn("ប្រជុំបទ"), "PT1H4M"), ("song0000005", sn("CRY 4 WHAT", "Tep Piseth", "ចម្រៀងថ្មី"), "PT3M"), ("song0000006", sn("Day Dream", "Mann Doss"), "PT3M"), ("song0000007", sn("Em cua", "Nhạc Việt"), "PT3M"))]}
        if path == "search":
            return {"items": [{"id": {"videoId": i}, "snippet": x} for i, x in (("camb0000001", sn("Street food in Phnom Penh", "Food tour")), ("camb0000002", sn("Cambodia Thailand border news")), ("camb0000003", sn("กัมพูชา Cambodia")),
                                                                                   ("camb0000004", sn("How Spain changed food")))]}
        return {"items": []}
    monkeypatch.setattr(bayon, "yt_api", api)
    c = {"bayon": dict(cfg(), channels=[], hide=["joke0000001"], skills_search=[], skills_released="2026-12-27T00:00:00+00:00", trend_songs=True, cambodia_search=["Cambodia travel"], course_review=[{"id": "PLteach", "channel": "Teacher", "title": "Excel"}])}
    bayon.run(c, playable=lambda v: True, short=lambda v: False)
    v = {x["id"]: x for x in json.loads((tmp_path / "life.json").read_text(encoding="utf-8"))["videos"]}
    assert {k: x.get("r") for k, x in v.items()} == {"seen0000001": None, "song0000001": 1, "song0000005": 1, "song0000006": 1, "camb0000001": 1}
    assert [v[f"song000000{i}"]["rk"] for i in (1, 5, 6)] == [1, 5, 6]
    assert v["seen0000001"]["title"] == "រៀន Excel '101'" and v["song0000001"]["topic"] == "songs" and v["song0000001"]["handle"] == "channel/UCs"
    k = json.loads((tmp_path / "courses.json").read_text(encoding="utf-8"))["courses"]
    assert [(x["id"], x["r"], x["title"], len(x["lessons"])) for x in k] == [("PLteach", 1, "Excel", 3)]


def test_likes_count_as_useful():
    import datetime as dt
    now = dt.datetime(2026, 12, 22, tzinfo=dt.timezone.utc)
    base = {"tier": "A", "lang": "en", "views": 10000, "published": "2026-11-22T00:00:00+00:00"}
    assert bayon.score(dict(base, likes=400), now) > bayon.score(dict(base, likes=10), now)


def test_public_service_videos(tmp_path, monkeypatch):
    """27 Dec (Mak): «សេវាសាធារណៈ» = the hand-picked list only; a removed, blocked or children's video leaves; no answer from YouTube = the file stays."""
    import json
    (tmp_path / "l.yaml").write_text('groups:\n - {key: docs, km: "ឯកសារ", en: "Documents", videos: [aaaaaaaaaaa, -bbbbbbbbbb, ccccccccccc, ddddddddddd, {id: eeeeeeeeeee, lang: en}]}\n', encoding="utf-8")
    monkeypatch.setattr(bayon, "PUBLIC_LIST", tmp_path / "l.yaml"); monkeypatch.setattr(bayon, "PUBLIC_OUT", tmp_path / "o.json")

    def item(i, **st):
        return {"id": i, "snippet": {"title": "T " + i, "channelTitle": "C", "channelId": "UCx", "publishedAt": "2026-10-30T01:00:00Z"}, "contentDetails": {"duration": "PT1M25S", **st.pop("cd", {})},
                "status": {"embeddable": True, "privacyStatus": "public", **st}, "statistics": {"viewCount": "20"}}
    items = [item("aaaaaaaaaaa"), item("-bbbbbbbbbb", embeddable=False), item("ccccccccccc", cd={"regionRestriction": {"blocked": ["KH"]}}), item("eeeeeeeeeee")]      # d = removed
    assert bayon.public_service(lambda *a, **k: {"items": items}, short=lambda i: False) == 2
    v = json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))["groups"][0]["videos"]
    assert [x["id"] for x in v] == ["aaaaaaaaaaa", "eeeeeeeeeee"] and v[0]["secs"] == 85 and v[0]["published"] == "2026-10-30" and [x["lang"] for x in v] == ["km", "en"]

    def down(*a, **k):
        raise OSError("503")
    assert bayon.public_service(down) == 0 and "aaaaaaaaaaa" in (tmp_path / "o.json").read_text(encoding="utf-8")


def test_a_school_course_for_kids_stays(tmp_path, monkeypatch):
    """27 Dec: YouTube marks the ministry's Grade 1 maths as "for kids": the course stays; a single video for kids still leaves; finds are measured before lessons."""
    monkeypatch.setattr(bayon, "OUT", tmp_path / "o.json"); monkeypatch.setattr(bayon, "STATE", tmp_path / "s.json"); monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    asked = []
    monkeypatch.setattr(bayon, "api_details", lambda ids: asked.append(list(ids)) or {i: {"secs": 90, "kids": True, "embed": True, "views": 1, "likes": 0} for i in ids})
    b = {"tier": "B", "lang": "km", "priv": True, "topic": "skills", "pl_topic": "skills", "channel": "MoEYS", "title": "មេរៀន", "added": "2026-12-01"}
    lib = {f"lesson0000{i}": dict(b, id=f"lesson0000{i}", course="PLk") for i in (1, 2, 3)}; lib["single00001"] = dict(b, id="single00001", found="search")
    (tmp_path / "s.json").write_text(json.dumps({"videos": lib, "channels": {}, "courses": {"PLk": {"id": "PLk", "title": "Grade 1", "channel": "MoEYS", "handle": "@m", "lang": "km", "ids": list(lib)[:3]}}}), encoding="utf-8")
    monkeypatch.setattr(bayon, "fetch_feed", lambda *a, **k: feed())
    bayon.run({"bayon": dict(cfg(), channels=[{"name": "MoEYS", "channel_id": "UCm", "tier": "B", "lang": "km", "topic": "skills", "private": True}], skills_search=[], trend_songs=False, cambodia_search=[], course_review=[])})
    assert asked[0][0] == "single00001" and [len(c["lessons"]) for c in json.loads((tmp_path / "courses.json").read_text(encoding="utf-8"))["courses"]] == [3]
    assert "single00001" not in json.loads((tmp_path / "s.json").read_text(encoding="utf-8"))["videos"]


def test_songs_by_place_in_the_cambodia_chart():
    """27 Dec 15:54 (Mak): most listened = places in YouTube's Cambodia chart over 7 days, not the world's views; older days do not count."""
    import datetime as dt
    now = dt.datetime(2026, 12, 27, 1, tzinfo=dt.timezone.utc)
    c = {"2026-12-27": ["new", "b", "a"], "2026-12-26": ["b", "a"], "2026-12-25": ["b", "a"], "2026-12-20": ["old", "a"]}
    assert bayon.song_ranks(c, now, 7) == ["b", "a", "new"] and "old" in bayon.song_ranks(c, now, 30)


def test_a_lesson_of_a_course_is_marked_for_life_skills(tmp_path):
    """28 Dec 21:52 (Mak): a video that is in Courses must not be in Life skills too. The file names the course; the page leaves the video out."""
    import datetime as dt
    now = dt.datetime(2026, 12, 28, 15, tzinfo=dt.timezone.utc)
    v = lambda i, **k: {"id": i, "title": i, "channel": "C", "topic": "skills", "lang": "km", "secs": 600, "priv": True, "found": "search", "added": "2026-12-20", "published": "2026-12-01", **k}
    lib = {i: v(i) for i in ("open1", "open2", "open3", "wait1", "wait2", "wait3", "alone")}
    state = {"videos": lib, "song_chart": {"2026-12-27": [], "2026-12-28": []}, "courses": {
        "PLopen": {"id": "PLopen", "title": "A", "channel": "C", "handle": "", "lang": "km", "ids": ["open1", "open2", "open3"]},
        "PLwait": {"id": "PLwait", "title": "B", "channel": "C", "handle": "", "lang": "km", "review": True, "ids": ["wait1", "wait2", "wait3"]}}}
    bayon.write_skills(state, {"skills_released": "2026-12-27", "course_review": [{"id": "PLwait"}]}, now, ())
    out = json.loads((tmp_path / "life.json").read_text(encoding="utf-8"))
    c = {x["id"]: x.get("c") for x in out["videos"]}
    assert c["open1"] == [{"id": "PLopen"}] and c["wait1"] == [{"id": "PLwait", "r": 1}] and c["alone"] is None
    assert out["song_days"] == 2        # the page says how many days were really counted


def test_song_numbers_are_the_places_of_today_and_are_read_again(tmp_path):
    """1 Jan 2027 21:40 (Mak): the page said #28 (7 days) and the summary #9 (today) for the same song. Now both are the chart of today."""
    import datetime as dt
    now = dt.datetime(2027, 1, 1, 14, tzinfo=dt.timezone.utc)
    lib = {i: {"id": i, "title": i, "channel": "C", "topic": "songs", "lang": "km", "secs": 200, "priv": True, "found": "trend", "added": "2026-12-30", "published": "2026-12-31", "views": 5} for i in ("hit", "new", "gone")}
    state = {"videos": lib, "courses": {}, "song_chart": {"2026-12-31": ["hit", "gone"], "2027-01-01": ["cover", "hit", "x", "new"]}}
    bayon.chart_now(state, lib, now, api=lambda *a, **k: {"items": [{"id": i, "snippet": {"title": {"cover": "បទ Khmer Cover Song សំនៀង..."}.get(i, i)}, "statistics": {"viewCount": "9"}} for i in ("cover", "new", "hit")]})
    bayon.write_skills(state, {}, now, ())
    v = {x["id"]: x for x in json.loads((tmp_path / "life.json").read_text(encoding="utf-8"))["videos"]}
    assert (v["new"]["rk"], v["hit"]["rk"], v["gone"].get("rk")) == (2, 3, None) and v["new"]["views"] == 9
    s = json.loads((tmp_path / "songs.json").read_text(encoding="utf-8"))
    assert [(x["id"], x.get("rk")) for x in s["songs"]] == [("new", 2), ("hit", 3), ("gone", None)] and s["chart_n"] == 3 and s["chart_at"].startswith("2027-01-01T14")
    out = json.loads((tmp_path / "life.json").read_text(encoding="utf-8"))["chart_out"]            # 22:25: the missing numbers are named
    assert out == [{"id": "cover", "rk": 1, "title": "បទ Khmer Cover Song"}]
    assert bayon.chart_name("A war song", {"chart_name_skip": ["war"]}) == "" and bayon.chart_name("X | By N | Y", {}) == "X"
    bayon.chart_now(state, lib, now, api=lambda *a, **k: 1 / 0)          # YouTube does not answer: the last chart stays
    assert state["song_chart"]["2027-01-01"] == ["cover", "new", "hit"]


def test_covers_of_the_chart_wait_for_mak_and_his_four_are_shown(tmp_path):
    """1 Jan 2027 22:35 (Mak): covers, Khmer songs with a foreign melody and songs new today belong to the top 30; foreign songs stay out."""
    import datetime as dt
    c = {"trend_skip": ["remix", "cover", "លំនាំបទ", "war"], "song_allow": ["cover", "លំនាំបទ"], "chart_show": ["yes0"]}
    it = lambda i, t: {"id": i, "snippet": {"title": t, "channelTitle": "C", "description": "", "publishedAt": "2026-12-30T00:00:00Z"}, "contentDetails": {"duration": "PT4M"}, "statistics": {"viewCount": "3"}}
    got = bayon.trending(c, songs_only=True, api=lambda *a, **k: {"items": [it("yes0", "កម្មខ្ញុំមែនទេ Khmer Cover Song"), it("wait", "បេះដូង លំនាំបទ 暗里着迷"), it("cn00", "怎麼一晃眼"), it("mix0", "បទ Remix"), it("war0", "បទ war cover")]})
    assert [v["id"] for v in got] == ["yes0", "wait"]
    now = dt.datetime(2027, 1, 1, 15, tzinfo=dt.timezone.utc)
    lib = {v["id"]: dict(v, lang="km", priv=True, secs=200, added="2027-01-01") for v in got}
    bayon.write_skills({"videos": lib, "courses": {}, "song_chart": {"2027-01-01": ["yes0", "wait"]}}, c, now, ())
    v = {x["id"]: x for x in json.loads((tmp_path / "life.json").read_text(encoding="utf-8"))["videos"]}
    assert "r" not in v["yes0"] and v["wait"]["r"] == 1 and v["yes0"]["rk"] == 1
