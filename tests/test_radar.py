import json
from datetime import datetime, timedelta, timezone

import pytest

from khmerasian.collect import YT_ID, parse_feed, parse_telegram, parse_youtube
from khmerasian.common import load_config
from khmerasian.radar import outlet_key, rank, skip_reason, tag
from khmerasian.text import hits, tokens

CFG = load_config()
NOW = datetime.now(timezone.utc)


def item(title, source, link, lang="en", hours=2, origin="news", topic=None):
    return {"id": title[:10] + source, "title": title, "summary": "", "link": link, "source": source,
            "lang": lang, "published": (NOW - timedelta(hours=hours)).isoformat(), "topic_hint": topic,
            "origin": origin}


def test_sport_is_never_ours():
    assert skip_reason("Cambodia beat Laos in AFF football qualifier", CFG) == "sport"
    assert skip_reason("កីឡាករគុនខ្មែរ ឈ្នះ", CFG) == "sport"
    assert skip_reason("Cambodia rice exports rise 20 percent", CFG) is None


def test_scam_warning_survives_crime_filter():
    assert skip_reason("Police arrest 20 in online scam targeting Cambodian job seekers", CFG) is None
    assert skip_reason("Man arrested after robbery in Phnom Penh", CFG) == "crime"


def test_policy_word_is_not_politics():
    # គោលនយោបាយ (policy) must not be dropped as politics
    assert skip_reason("គោលនយោបាយ ពន្ធ ថ្មី សម្រាប់ ការនាំចេញ អង្ករ", CFG) is None


def test_topics_and_countries():
    it = tag(item("Vietnam and Thailand cut rice export prices as Cambodia exports rise", "Reuters", "https://reuters.com/a"), CFG)
    assert "economy" in it["topics"]
    assert {"vietnam", "thailand", "cambodia"} <= set(it["countries"])
    km = tag(item("ទេសចរបរទេសមកកម្ពុជាកើនឡើង", "Fresh News", "https://freshnewsasia.com/a", lang="km"), CFG)
    assert "travel" in km["topics"] and "cambodia" in km["countries"]


def test_khmer_words_are_split():
    t = tokens("កម្ពុជានាំចេញអង្ករទៅកាន់ប្រទេសចិន")
    assert "អង្ករ" in t or any("អង្ករ" in w for w in t)


def test_brands_of_one_owner_count_once():
    a = outlet_key("Fresh News", "https://www.freshnewsasia.com/x", CFG)
    b = outlet_key("Fresh News English", "https://news.google.com/rss/articles/1", CFG)
    c = outlet_key("Fresh News (Telegram)", "https://t.me/x/1", CFG)
    assert a == b == c
    assert outlet_key("Khmer Times", "https://www.khmertimeskh.com/1", CFG) != a


def test_story_needs_two_independent_outlets():
    items = [
        item("Cambodia garment exports to US fall after new tariff", "Fresh News", "https://freshnewsasia.com/1"),
        item("Cambodia's garment exports to the US fall after tariff hike", "Fresh News English", "https://freshnewsasia.com/2"),
    ]
    data = rank(CFG, items)
    assert not data["lists"]["en"]          # one owner = one outlet = not yet a talking point
    items.append(item("Garment exports from Cambodia fall as US tariff bites", "Khmer Times", "https://khmertimeskh.com/3"))
    data = rank(CFG, items)
    assert data["lists"]["en"] and data["lists"]["en"][0]["outlets"] == 2


def test_regional_story_gets_bonus():
    one = [item("Cambodia raises minimum wage for garment workers", s, f"https://{s}.com/1") for s in ("a", "b")]
    reg = [item("ASEAN ministers agree tariff response for Vietnam, Thailand and Indonesia exporters", s, f"https://{s}.com/2")
           for s in ("c", "d")]
    data = rank(CFG, one + reg)
    lst = data["lists"]["en"]
    assert lst[0]["title"].startswith("ASEAN")


def test_facebook_tip_without_news_waits_for_a_source():
    tip = item("ពលករខ្មែរនៅថៃ ត្រូវការលិខិតអនុញ្ញាតការងារថ្មី", "Facebook", "https://facebook.com/p/1",
               lang="km", origin="tip")
    data = rank(CFG, [tip])
    assert data["tips"] and data["tips"][0]["needs_source"]


def test_daily_mix_brings_a_travel_story_in():
    econ = [item(f"Cambodia economy story number {i} about inflation {w}", s, f"https://{s}{i}.com/x")
            for i, w in enumerate(["alpha", "bravo", "charlie", "delta", "echo", "foxtrot"]) for s in ("p", "q")]
    travel = [item("Visa-free travel between Cambodia and Laos starts next month", s, f"https://{s}.com/t", hours=30)
              for s in ("r", "t")]
    data = rank(CFG, econ + travel)
    assert any("travel" in s["topics"] for s in data["lists"]["en"])


def test_google_news_publisher_is_split_off():
    rss = """<?xml version="1.0"?><rss><channel><item><title>Cambodia tourism up 15% - Khmer Times</title>
    <link>https://news.google.com/rss/articles/abc</link><pubDate>DATE</pubDate></item></channel></rss>""".replace(
        "DATE", NOW.strftime("%a, %d %b %Y %H:%M:%S GMT"))
    out = parse_feed({"name": "GN", "url": "https://news.google.com/rss/search?q=x", "lang": "en"}, raw=rss)
    assert out[0]["title"] == "Cambodia tourism up 15%" and out[0]["source"] == "Khmer Times"


def test_telegram_preview_is_parsed():
    page = """<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="demo/42">
    <div class="tgme_widget_message_text js-message_text" dir="auto">ក្រសួងទេសចរណ៍៖ ទេសចរបរទេសកើនឡើង ២០ភាគរយ<br/>ព័ត៌មានបន្ថែម...</div>
    <time datetime="%s" class="time">10:00</time></div></div>""" % NOW.isoformat()
    out = parse_telegram({"name": "Demo", "handle": "demo", "outlet": "Fresh News"}, page)
    assert out and out[0]["link"] == "https://t.me/demo/42" and out[0]["lang"] == "km"
    assert out[0]["source"] == "Fresh News"


@pytest.mark.parametrize("word,text,ok", [("port", "support for farmers", False), ("port", "new port opens", True),
                                          ("អង្ករ", "នាំចេញអង្ករ", True)])
def test_keyword_match(word, text, ok):
    assert bool(hits([word], text)) is ok


def test_short_words_are_whole_words():
    assert skip_reason("2026 global affairs wrap-up", CFG) is None
    assert skip_reason("Fitch affirms Malaysia rating", CFG) is None
    assert skip_reason("Cambodia hosts AFF Championship", CFG) == "sport"


def test_india_only_story_is_skipped():
    assert skip_reason("Air India gets ₹30,000 crore boost from Tata and Singapore Airlines", CFG) == "outside_region"
    assert skip_reason("India and Cambodia sign rice trade deal", CFG) is None


def test_long_post_title_is_cut_to_one_line():
    body = "PH leads discussion on ease of travel at ASEAN meeting\n\nMANILA – " + "word " * 100
    rss = ("<?xml version='1.0'?><rss><channel><item><title><![CDATA[" + body + " - Facebook]]></title>"
           "<link>https://news.google.com/rss/articles/x</link></item></channel></rss>")
    out = parse_feed({"name": "GN", "url": "https://news.google.com/rss/search?q=x", "lang": "en"}, raw=rss)
    assert out[0]["title"] == "PH leads discussion on ease of travel at ASEAN meeting"


def test_telegram_photo_is_kept_as_embed_link():
    page = """<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="demo/7">
    <a class="tgme_widget_message_photo_wrap" style="background-image:url('https://cdn/x.jpg')"></a>
    <div class="tgme_widget_message_text js-message_text">Cambodia rice exports to China rise 20 percent this year</div>
    <time datetime="%s">10:00</time></div></div>""" % NOW.isoformat()
    out = parse_telegram({"name": "Demo", "handle": "demo", "lang": "en"}, page)
    assert out[0]["media"] == "photo"
    other = item("Cambodia rice exports to China rise by 20 percent", "Khmer Times", "https://khmertimeskh.com/r")
    data = rank(CFG, out + [other])
    m = data["lists"]["en"][0]["media"]
    assert m and m[0]["link"] == "https://t.me/demo/7" and m[0]["type"] == "photo"


def test_different_stories_sharing_two_words_stay_apart():
    a = item("Vietnam, China account for over half of tourist arrivals in Cambodia as Thai market collapses", "The Star", "https://thestar.com.my/1")
    b = item("FASMEC: Exit of major Thai brands creates market expansion opportunities for Cambodian SMEs", "BTV", "https://t.me/BTVNEWSGlobal/9770")
    c = item("Thai market collapse leaves Vietnam and China as Cambodia's top tourist sources", "Khmer Times", "https://khmertimeskh.com/2")
    data = rank(CFG, [a, b, c])
    lst = data["lists"]["en"]
    assert lst and all("t.me/BTVNEWSGlobal/9770" not in r["link"] for s in lst for r in s["refs"])


def test_youtube_video_becomes_headline_and_embed():
    xml = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
    <entry><yt:videoId>abc123</yt:videoId><title>ក្រសួងពាណិជ្ជកម្ម៖ ការនាំចេញអង្ករកើនឡើង</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=abc123"/><published>%s</published></entry></feed>""" % NOW.isoformat()
    out = parse_youtube({"name": "BTV News Cambodia", "outlet": "BTV", "lang": "km"}, xml)
    assert out and out[0]["link"] == "https://www.youtube.com/watch?v=abc123"
    assert out[0]["media"] == "video" and out[0]["source"] == "BTV" and out[0]["lang"] == "km"


def test_youtube_id_found_on_channel_page():
    page = '<link rel="canonical" href="https://www.youtube.com/channel/UC4YFwRKcGfO88n3MkNd1rfQ">'
    assert YT_ID.search(page).group(1) == "UC4YFwRKcGfO88n3MkNd1rfQ"


def test_youtube_is_a_platform_not_one_outlet():
    a = outlet_key("Hang Meas", "https://www.youtube.com/watch?v=1", CFG)
    b = outlet_key("TVK", "https://www.youtube.com/watch?v=2", CFG)
    assert a != b


def test_btv_and_bayon_tv_are_one_owner():
    assert outlet_key("BTV", "https://t.me/btvnewscambodia/1", CFG) == outlet_key("Bayon TV", "https://t.me/bayontv/1", CFG)


def test_regional_outlet_sections_count_once():
    assert outlet_key("Bangkok Post – Business", "", CFG) == outlet_key("Bangkok Post", "https://www.bangkokpost.com/x", CFG)


def test_state_media_is_marked_but_not_boosted():
    items = [item("Ministry sets new rice export rules for 2027 season", "TVK", "https://t.me/TVKCambodia/1", topic="economy"),
             item("Ministry sets new rice export rules for 2027 season", "Khmer Times", "https://khmertimeskh.com/1", topic="economy")]
    stories = [s for lst in rank(CFG, items)["lists"].values() for s in lst]
    assert stories and stories[0]["official"]


def test_watch_picks_khmer_made_full_episodes_one_per_channel():
    from khmerasian.watch import choose, video_id
    def c(i, ch, km=False, ep=True, short=False, title=None, h=1):
        link = f"https://www.youtube.com/{'shorts/' if short else 'watch?v='}{i}"
        return {"id": video_id(link), "title": title or f"Series {chr(64 + int(i[-1]))} ភាគទី 3", "link": link, "channel": ch,
                "khmer_made": km, "episode": ep, "published": (NOW - timedelta(hours=h)).isoformat()}
    cands = [c("AAAAAAAAAA1", "TVB"), c("AAAAAAAAAA2", "TVB", h=0), c("AAAAAAAAAA3", "Hang Meas", km=True, h=5),
             c("AAAAAAAAAA4", "PNN", short=True), c("AAAAAAAAAA5", "PNN", title="Trailer: new series"),
             c("AAAAAAAAAA6", "PNN", ep=False, h=2)]
    picks = choose(cands, 3, ["trailer"], hide=["https://www.youtube.com/watch?v=AAAAAAAAAA1"])
    assert [p["id"] for p in picks] == ["AAAAAAAAAA3", "AAAAAAAAAA2", "AAAAAAAAAA6"]


def test_watch_one_episode_per_series():
    from khmerasian.watch import series
    a = "[ENG SUB] បងស្រីធំប្រឡូកពិភពគុន (Apple Colada) 06/30 | រឿងភាគហុងកុងនិយាយភាសាខ្មែរ #TVBCambodiaDrama"
    b = "[ENG SUB] បងស្រីធំប្រឡូកពិភពគុន (Apple Colada) 05/30 | រឿងភាគហុងកុងនិយាយភាសាខ្មែរ #TVBCambodiaDrama"
    assert series(a) == series(b) and series(a) != series("រឿង ផ្កាថ្ម ភាគទី 12")


def test_watch_sections_and_film_shown_once(tmp_path, monkeypatch):
    import khmerasian.watch as w
    vids = {
        "S": [("SSSSSSSSSS3", "Love Story EP.3 [ENG SUB]"), ("SSSSSSSSSS2", "Love Story EP.2 [ENG SUB]"),
              ("SSSSSSSSSS1", "Love Story EP.1 [ENG SUB]"), ("GGGGGGGGGG5", "Gap Story EP.5"), ("GGGGGGGGGG4", "Gap Story EP.4"),
              ("GGGGGGGGGG2", "Gap Story EP.2")],
        "F": [("FFFFFFFFFF1", "Aimless Bullet (1961)"), ("FFFFFFFFFF2", "A Coachman (1961)")],
        "T": [("TTTTTTTTTT1", "JUMANJI 3 | Official Trailer"), ("TTTTTTTTTT2", "Behind the scenes clip")],
    }
    def fake(ch, age):
        return [{"title": t, "link": f"https://www.youtube.com/watch?v={i}", "published": (NOW - timedelta(hours=k + 1)).isoformat()}
                for k, (i, t) in enumerate(vids[ch["name"]])]
    monkeypatch.setattr(w, "fetch_youtube", fake)
    monkeypatch.setattr(w, "OUT", tmp_path / "watch.json")
    monkeypatch.setattr(w, "STATE", tmp_path / "watch_series.json")
    monkeypatch.setattr(w, "playable_here", lambda vid: vid != "FFFFFFFFFF1")   # first film is age-restricted
    cfg = {"watch": {"sections": {"series": 3, "film": 1, "trailer": 3}, "skip_words": ["trailer", "behind the scenes"],
                     "channels": [{"name": "S", "kind": "series", "require": "EP"}, {"name": "F", "kind": "film"},
                                  {"name": "T", "kind": "trailer", "require": "trailer|teaser"}]}}
    d1 = w.run(cfg, send=False)
    kinds = {p["kind"]: p["id"] for p in d1["picks"]}
    assert kinds == {"series": "SSSSSSSSSS1", "film": "FFFFFFFFFF2", "trailer": "TTTTTTTTTT1"}   # Gap Story: no Episode 1; film 1 cannot play
    ser = next(p for p in d1["picks"] if p["kind"] == "series")
    assert [e["n"] for e in ser["episodes"]] == [1, 2, 3]
    data = json.loads((tmp_path / "watch.json").read_text())
    data["date"] = "2000-01-01"                       # pretend that was yesterday
    (tmp_path / "watch.json").write_text(json.dumps(data))
    d2 = w.run(cfg, send=False)
    assert [p["id"] for p in d2["picks"] if p["kind"] == "film"] == []          # film 2 was shown, film 1 cannot play


def test_series_needs_episode_one_and_no_gap():
    from khmerasian.watch import in_order
    assert in_order({"1": 0, "2": 0, "3": 0, "5": 0}) == [1, 2, 3]
    assert in_order({"2": 0, "3": 0, "4": 0}) == []


def test_previews_are_not_episodes():
    from khmerasian.watch import track_series
    import khmerasian.watch as w
    assert w.series("[ENG SUB] The Melody of Love EP01｜x") == w.series("The Melody of Love｜Preview EP06 | x")
    assert hits(["preview"], "The Melody of Love｜Preview EP06 | x")


# the site rules without Gemini: 2 outlets are enough and stories without an AI summary may be shown
LOOSE = {**CFG, "radar": {**CFG["radar"], "publish_unchecked": True, "new_min_outlets": 2}}


def test_site_gets_no_sensitive_stories_and_one_headline_per_outlet(tmp_path, monkeypatch):
    import khmerasian.radar as R
    monkeypatch.setattr(R, "DATA", tmp_path / "data")
    (tmp_path / "docs").mkdir()
    items = [item("Cambodia rice exports rise 20% in November", "Khmer Times", "https://khmertimeskh.com/1", topic="economy"),
             item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy"),
             item("Rice exports to China rise 20% in November, ministry says", "Khmer Times", "https://khmertimeskh.com/2", topic="economy"),
             item("Border troops clash near Preah Vihear temple area", "Khmer Times", "https://khmertimeskh.com/3", topic="economy"),
             item("Border troops clash near Preah Vihear temple, army says", "Phnom Penh Post", "https://phnompenhpost.com/3", topic="economy")]
    site = R.publish(R.rank(CFG, items), LOOSE)
    titles = [s["title"] for s in site["stories"]]
    assert any("rice" in t.lower() for t in titles) and not any("Border" in t for t in titles)
    rice = next(s for s in site["stories"] if "rice" in s["title"].lower())
    assert [r["source"] for r in rice["refs"]].count("Khmer Times") == 1
    assert (tmp_path / "docs" / "radar.json").exists()


def test_site_keeps_earlier_runs_and_counts_what_it_shows(tmp_path, monkeypatch):
    import khmerasian.radar as R
    monkeypatch.setattr(R, "DATA", tmp_path / "data")
    (tmp_path / "docs").mkdir()
    run1 = [item("Cambodia rice exports rise 20% in November", "Khmer Times", "https://khmertimeskh.com/1", topic="economy"),
            item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy")]
    R.publish(R.rank(CFG, run1), LOOSE)
    run2 = [item("New bus line links Phnom Penh and Siem Reap airport", "Khmer Times", "https://khmertimeskh.com/9", topic="travel"),
            item("Phnom Penh and Siem Reap airport get new bus line", "Phnom Penh Post", "https://phnompenhpost.com/9", topic="travel"),
            item("Rice exports to China rise 20% in November, say traders", "Cambodianess", "https://cambodianess.com/1", topic="economy"),
            item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy")]
    site = R.publish(R.rank(CFG, run2), LOOSE)
    titles = [s["title"] for s in site["stories"]]
    assert any("bus" in t for t in titles)                       # new story
    rice = [s for s in site["stories"] if "Rice" in s["title"]]
    assert len(rice) == 1                                       # earlier story kept once, not twice
    assert rice[0]["outlets"] == len(rice[0]["refs"]) == 3       # Khmer Times from run 1 kept; count = what is shown


def test_ai_summaries_only_from_outlet_text_and_only_new_stories(monkeypatch):
    import khmerasian.brief as B
    seen = []
    def fake(model, key, prompt):
        seen.append(prompt)
        return {"title_km": "ចំណងជើង", "title_en": "Headline", "brief_km": "សង្ខេប។", "brief_en": "Summary."}
    monkeypatch.setattr(B, "_call", fake)
    monkeypatch.setattr(B, "ai_check", lambda *a: [])
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    stories = [{"key": "a", "refs": [{"source": "Khmer Times", "title": "Rice exports rise 20%", "summary": "Exports to China grew."}]},
               {"key": "b", "brief_km": "already", "refs": [{"source": "X", "title": "Old story"}]},
               {"key": "c", "refs": [{"source": "Y", "title": "Third"}]}]
    n = B.add_briefs(stories, {"brief": {"max_per_run": 1}})
    assert n == 1 and stories[0]["brief_en"] == "Summary." and stories[0]["ai"]
    assert "c" not in [s["key"] for s in stories if s.get("brief_en")]          # limit per run
    assert "Rice exports rise 20%" in seen[0] and "Exports to China grew." in seen[0] and "Old story" not in seen[0]
    monkeypatch.delenv("GEMINI_API_KEY")
    assert B.add_briefs([{"key": "d", "refs": []}], {}) == 0                     # no key: nothing happens


def test_code_check_numbers_and_names():
    from khmerasian.brief import code_check
    refs = [{"source": "Khmer Times", "title": "Rice exports rise 20% to 1,200 tonnes in Kampot", "summary": "Exports to China grew."},
            {"source": "Fresh News", "title": "ការនាំចេញអង្ករកើនឡើង ២០%"}]
    good = {"title_km": "អង្ករ ២០%", "title_en": "Rice exports up 20%",
            "brief_km": "ការនាំចេញកើន ២០%។", "brief_en": "Rice exports from Kampot rose 20% to 1200 tonnes. Most went to China."}
    assert code_check(good, refs, countries=["Cambodia"]) == []
    bad = dict(good, brief_en="Rice exports rose 25% to 1200 tonnes, said Minister Sok Chenda in Kampot.")
    assert code_check(bad, refs) == ["number 25 is not in the sources"]     # Khmer outlet too: names left to the checker AI
    probs = code_check(bad, refs[:1], countries=["Cambodia"])               # English outlets only: names checked by code
    assert any("25" in p for p in probs) and any("Sok" in p for p in probs) and any("Chenda" in p for p in probs)
    # official names from the list are allowed; Khmer digits count as numbers
    named = dict(good, brief_en="Samdech Techo Hun Sen welcomed the 20% rise in Kampot.")
    assert code_check(named, refs[:1], names=[{"km": "សម្តេចតេជោ ហ៊ុន សែន", "en": "Samdech Techo Hun Sen"}]) == []
    assert code_check(dict(good, title_en="Rice Exports Surge In Kampot", brief_en="Chinese buyers took most."), refs[:1]) == []
    assert code_check(dict(good, brief_km="កើន ៣០%។"), refs) == ["number 30 is not in the sources"]


def test_failed_check_rewrites_once_then_headline_only(monkeypatch, tmp_path):
    import khmerasian.brief as B
    monkeypatch.setattr(B, "FAILED", tmp_path / "ai_failed.json")
    calls = {"n": 0}
    def fake(model, key, prompt):
        calls["n"] += 1
        return {"title_km": "ក", "title_en": "Rice", "brief_km": "ខ។", "brief_en": "Exports rose 99%."}
    monkeypatch.setattr(B, "_call", fake)
    monkeypatch.setattr(B, "ai_check", lambda *a: [])
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    s = {"key": "a", "title": "Rice exports rise 20%", "refs": [{"source": "KT", "title": "Rice exports rise 20%"}]}
    report = []
    assert B.add_briefs([s], {}, report) == 0
    assert calls["n"] == 2 and "brief_en" not in s and s["ai_failed"] == 1      # one rewrite, then headline only
    assert report[0].startswith("❌") and "99" in report[0]
    # 11 Dec: same outlets again = not paid for again (no AI call)
    calls["n"] = 0
    assert B.add_briefs([s], {}, report) == 0 and calls["n"] == 0 and s["ai_failed"] == 1
    # a new outlet gives it one more try; the checker AI can also stop it, and a story that failed twice is not tried again
    s["refs"].append({"source": "Fresh News", "title": "Rice exports rise 20%"})
    monkeypatch.setattr(B, "_call", lambda *a: {"title_km": "ក", "title_en": "Rice", "brief_km": "ខ។", "brief_en": "Exports rose 20%."})
    monkeypatch.setattr(B, "ai_check", lambda *a: ["cause not in sources"])
    B.add_briefs([s], {}, report)
    assert s["ai_failed"] == 2 and "brief_en" not in s
    assert B.add_briefs([s], {}, []) == 0
    monkeypatch.setattr(B, "ai_check", lambda *a: [])
    s2 = {"key": "b", "title": "x", "refs": [{"source": "KT", "title": "Rice exports rise 20%"}]}
    assert B.add_briefs([s2], {}, report) == 1 and s2["checked"] is True and report[-1].startswith("✅")


def test_same_event_in_khmer_and_english_becomes_one_story():
    from khmerasian.radar import merge_languages
    km = {"key": "k", "lang": "km", "title": "អាពាហ៍ពិពាហ៍ខ្មែរ", "outlets": 2, "latest": "2026-12-03T05:00:00+00:00",
          "title_en": "UNESCO inscribes Khmer wedding on intangible heritage list",
          "refs": [{"source": "TVK", "title": "x", "link": "https://t.me/TVKCambodia/1"}, {"source": "BTV", "title": "y", "link": "https://t.me/btvnews/1"}]}
    en = {"key": "e", "lang": "en", "title": "Khmer wedding joins UNESCO list", "outlets": 1, "latest": "2026-12-03T06:00:00+00:00",
          "title_en": "Khmer wedding inscribed on UNESCO intangible heritage list",
          "refs": [{"source": "Khmer Times", "title": "z", "link": "https://khmertimeskh.com/1"}]}
    other = {"key": "o", "lang": "en", "title": "Bus line", "outlets": 2, "latest": "2026-12-03T04:00:00+00:00",
             "title_en": "New bus line links Phnom Penh airport", "refs": []}
    out = merge_languages([km, en, other], CFG)
    assert len(out) == 2
    merged = next(s for s in out if s["key"] == "k")
    assert merged["outlets"] == 3 and merged["merged"] == ["e"]


def test_one_photo_prefers_telegram_photo_then_youtube_then_telegram_video():
    from khmerasian.photos import pick_embed
    m = [{"type": "video", "link": "https://t.me/a/1"}, {"type": "video", "link": "https://www.youtube.com/watch?v=x"},
         {"type": "photo", "link": "https://t.me/b/2"}]
    assert pick_embed(m)[0]["link"] == "https://t.me/b/2"
    assert pick_embed(m[:2])[0]["link"].startswith("https://www.youtube.com")
    assert pick_embed(m[:1])[0]["link"] == "https://t.me/a/1" and pick_embed([]) == []


def test_place_photo_only_for_a_place_we_can_name(monkeypatch, tmp_path):
    import khmerasian.photos as P
    monkeypatch.setattr(P, "CACHE", tmp_path / "c.json")
    calls = []
    monkeypatch.setattr(P, "commons_search", lambda q: calls.append(q) or [{"src": "https://upload.wikimedia.org/x.jpg", "page": "p", "author": "A", "licence": "CC BY-SA 4.0", "title": "t"}])
    cfg = {"photos": {"places": {"singapore": {"label": {"en": "Singapore"}, "query": "Singapore Marina Bay"},
                                 "nepal": {"label": {"en": "Nepal"}, "query": "Kathmandu", "words": ["nepal"]}}}}
    st = [{"key": "a", "countries": ["singapore"], "media": [], "refs": []},
          {"key": "b", "countries": [], "title_en": "Nepal opens new airport", "media": [], "refs": []},
          {"key": "e", "countries": [], "title_en": "Nepal declares missing people dead", "media": [], "refs": []},
          {"key": "c", "countries": [], "title_en": "Investing legend dies at 96", "media": [], "refs": []},
          {"key": "d", "countries": ["singapore"], "media": [{"link": "https://t.me/x/1"}], "refs": []}]
    assert P.add_photos(st, cfg) == 2
    assert st[0]["photo"]["illus"] and st[1]["photo"]["place"] == {"en": "Nepal"}
    assert "photo" not in st[2] and "photo" not in st[3]          # no place, or an original post to embed
    assert "photo" not in st[4]                                   # news of deaths: no pretty place photo
    assert calls == ["Singapore Marina Bay", "Kathmandu"]


def test_topic_photo_first_then_place(monkeypatch, tmp_path):
    import khmerasian.photos as P
    monkeypatch.setattr(P, "CACHE", tmp_path / "c.json")
    monkeypatch.setenv("UNSPLASH_ACCESS_KEY", "k")
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    monkeypatch.setattr(P, "photo_words", lambda s, c: "data breach laptop")
    monkeypatch.setattr(P, "fits", lambda s, ph, c: 0)
    monkeypatch.setattr(P, "_get", lambda url, h: {})      # the "photo used" ping
    monkeypatch.setattr(P, "unsplash_search", lambda w, k: [{"src": "https://images.unsplash.com/x", "page": "p", "author": "Ann",
                                                             "author_page": "a", "licence": "Unsplash License", "site": "Unsplash", "ping": "u"}])
    monkeypatch.setattr(P, "commons_search", lambda q: [{"src": "c", "page": "p", "author": "B", "licence": "CC BY", "title": "t"}])
    cfg = {"photos": {"places": {"singapore": {"label": {"en": "Singapore"}, "query": "Singapore"}}}}
    st = [{"key": "a", "countries": ["singapore"], "title_en": "UOB-Kay Hian data breach hits 85,000", "media": [], "refs": []}]
    P.add_photos(st, cfg)
    assert st[0]["photo"]["kind"] == "topic" and st[0]["photo"]["author"] == "Ann" and "ping" not in st[0]["photo"]
    monkeypatch.delenv("UNSPLASH_ACCESS_KEY")                 # no key: place photo as before
    st = [{"key": "b", "countries": ["singapore"], "title_en": "x", "media": [], "refs": []}]
    P.add_photos(st, cfg)
    assert st[0]["photo"]["kind"] == "place"


def test_repeats_merge_into_the_first_story(monkeypatch, tmp_path):
    import khmerasian.dedupe as D
    from khmerasian.radar import outlet_key
    monkeypatch.setattr(D, "CACHE", tmp_path / "d.json")
    asked = []
    def ask(pairs, cfg):
        asked.extend(pairs)
        return {i for i, (a, b) in enumerate(pairs) if "praises" in (a.get("title_en") or "").lower() and "commends" in (b.get("title_en") or "").lower()}
    monkeypatch.setattr(D, "_ask", ask)
    mk = lambda k, t, src, first: {"key": k, "lang": "en", "title": t, "title_en": t, "countries": ["cambodia"], "first": first,
                                   "latest": first, "outlets": 1, "media": [], "refs": [{"source": src, "title": t, "link": f"https://{src}.com/{k}"}]}
    a = mk("a", "Hun Sen praises government and tax department on revenue collection", "khmertimes", "2026-12-04T08:00:00+07:00")
    b = mk("b", "Hun Sen commends government and tax department for revenue collection", "freshnews", "2026-12-04T15:00:00+07:00")
    c = mk("c", "Vietnam and Singapore pledge deeper strategic partnership", "cna", "2026-12-04T15:00:00+07:00")
    rep = []
    out = D.dedupe([a, b, c], {}, outlet_key, rep)
    assert [s["key"] for s in out] == ["a", "c"]                   # the repeat joined the FIRST story
    assert a["outlets"] == 2 and a["merged"] == ["b"] and rep and rep[0].startswith("🔁")
    assert all("Vietnam" not in (x.get("title_en") or "") for p in asked for x in p)   # unrelated story never asked


def test_region_quota_40_40_20():
    from khmerasian.dedupe import pick_by_quota
    cands = [{"region": r, "i": i} for i, r in enumerate(["western"] * 6 + ["cambodia"] * 6 + ["asia"] * 6)]
    got = pick_by_quota(cands, {"radar": {"new_per_run": 10}})
    from collections import Counter
    assert Counter(c["region"] for c in got) == {"cambodia": 4, "asia": 4, "western": 2}
    few = [{"region": r} for r in ["cambodia"] * 2 + ["asia"] * 8 + ["western"] * 8]
    got = pick_by_quota(few, {"radar": {"new_per_run": 10}})
    assert Counter(c["region"] for c in got) == {"cambodia": 2, "asia": 6, "western": 2}   # Western stays at 20%


def test_new_topics_need_three_outlets_and_a_checked_summary(tmp_path, monkeypatch):
    import khmerasian.radar as R
    monkeypatch.setattr(R, "DATA", tmp_path / "data")
    (tmp_path / "docs").mkdir()
    two = [item("Cambodia rice exports rise 20% in November", "Khmer Times", "https://khmertimeskh.com/1", topic="economy"),
           item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy")]
    strict = {**CFG, "radar": {**CFG["radar"], "publish_unchecked": True}}
    assert R.publish(R.rank(CFG, two), strict)["stories"] == []          # only 2 outlets: not a new topic yet
    three = two + [item("Cambodia rice exports climb 20% in November", "Cambodianess", "https://cambodianess.com/1", topic="economy")]
    assert len(R.publish(R.rank(CFG, three), strict)["stories"]) == 1
    (tmp_path / "docs" / "radar.json").unlink()
    site = R.publish(R.rank(CFG, three), CFG)                            # no checked AI summary: not published
    assert site["stories"] == [] and any(x.startswith("🚫") for x in site["report"])


def test_asia_and_western_places_filled_by_the_ai_editor(monkeypatch):
    import khmerasian.brief as B
    from khmerasian.dedupe import fill_from_singles
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(B, "_post", lambda *a, **k: {"pick": [2, 1, 3]})
    mk = lambda t, src: {"key": t[:5], "title": t, "outlets": 1, "countries": [], "refs": [{"source": src, "title": t, "link": "https://x/" + t[:5]}]}
    singles = [mk("Thailand raises minimum wage for factory workers", "Bangkok Post"),
               mk("Vietnam rice exports hit record in November", "VnExpress"),
               mk("US Federal Reserve holds interest rates", "CNA")]
    cfg = {"radar": {"new_per_run": 5}, "regions": {"quota": {"cambodia": 0.4, "asia": 0.4, "western": 0.2}},
           "countries": {"thailand": {"en": ["thailand"]}, "vietnam": {"en": ["vietnam"]}}}
    got = fill_from_singles([{"region": "cambodia"}, {"region": "cambodia"}], singles, [], set(), cfg)
    assert [g["title"][:7] for g in got] == ["Vietnam", "Thailan", "US Fede"]       # 2 Asia + 1 Western, editor's order


def test_one_photo_never_on_two_stories(monkeypatch, tmp_path):
    import khmerasian.photos as P
    monkeypatch.setattr(P, "CACHE", tmp_path / "c.json")
    hand = lambda q: {"src": "https://images.unsplash.com/photo-1521791136064?ixid=" + q, "author": "Cytonn", "kind": "topic"}
    a = {"key": "a", "published": "2026-12-03", "media": [], "refs": [], "photo": hand("one")}
    b = {"key": "b", "published": "2026-12-04", "media": [], "refs": [], "photo": hand("two")}   # same photo, other address
    seen = []
    monkeypatch.setattr(P, "topic_photo", lambda s, cfg, cache, used: seen.append(set(used)) or None)
    P.add_photos([b, a], {})
    assert a["photo"]["author"] == "Cytonn" and "photo" not in b          # the earlier story keeps it; the later loses it
    assert seen and "https://images.unsplash.com/photo-1521791136064" in seen[0]   # and cannot pick it again


def test_story_time_on_site_is_when_it_arrived_not_the_article_time(tmp_path, monkeypatch):
    """Mak, 5 Dec: a story added by the 22:44 run showed "14 hours ago" and was missed. A new story gets the run's
    time (and the 🆕 label on the site); a story already on the site keeps its first time."""
    import khmerasian.radar as R
    monkeypatch.setattr(R, "DATA", tmp_path / "data")
    (tmp_path / "docs").mkdir()
    run1 = [item("Cambodia rice exports rise 20% in November", "Khmer Times", "https://khmertimeskh.com/1", topic="economy", hours=14),
            item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy", hours=13)]
    d1 = R.rank(CFG, run1)
    s1 = R.publish(d1, LOOSE)
    rice = next(s for s in s1["stories"] if "ice" in s["title"])
    assert rice["published"] == d1["updated"] and s1["new"] == 1       # arrived now, not 14 hours ago
    run2 = run1 + [item("New bus line links Phnom Penh and Siem Reap airport", "Khmer Times", "https://khmertimeskh.com/9", topic="travel"),
                   item("Phnom Penh and Siem Reap airport get new bus line", "Phnom Penh Post", "https://phnompenhpost.com/9", topic="travel")]
    d2 = R.rank(CFG, run2)
    d2["updated"] = (datetime.fromisoformat(d1["updated"]) + timedelta(hours=8)).isoformat()
    s2 = R.publish(d2, LOOSE)
    by = {("bus" if "bus" in s["title"] else "rice"): s for s in s2["stories"]}
    assert by["rice"]["published"] == d1["updated"]                     # kept its first time
    assert by["bus"]["published"] == d2["updated"] and s2["new"] == 1


def test_new_stories_come_from_the_whole_pool_not_only_the_digest_lists(tmp_path, monkeypatch):
    """Mak, 6 Dec: the 06:47 run found 49 stories but added 0, because the site only looked at the digest's short
    lists, which were full of stories already on the site. New stories lower in the pool must be taken too."""
    import khmerasian.radar as R
    monkeypatch.setattr(R, "DATA", tmp_path / "data")
    (tmp_path / "docs").mkdir()
    old = [item("Cambodia rice exports rise 20% in November", "Khmer Times", "https://khmertimeskh.com/1", topic="economy", hours=3),
           item("Cambodia rice exports up 20 percent in November", "Phnom Penh Post", "https://phnompenhpost.com/1", topic="economy", hours=3)]
    s1 = R.publish(R.rank(CFG, old), LOOSE)
    assert len(s1["stories"]) == 1
    fresh = [item("New bus line links Phnom Penh and Siem Reap airport", "Khmer Times", "https://khmertimeskh.com/9", topic="travel"),
             item("Phnom Penh and Siem Reap airport get new bus line", "Phnom Penh Post", "https://phnompenhpost.com/9", topic="travel")]
    d2 = R.rank(CFG, old + fresh)
    d2["updated"] = (datetime.fromisoformat(d2["updated"]) + timedelta(hours=8)).isoformat()
    d2["lists"] = {"km": [], "en": [s for s in d2["pool"] if "ice" in s["title"]]}   # digest shows only the old story
    s2 = R.publish(d2, LOOSE)
    assert any("bus" in s["title"] for s in s2["stories"]) and s2["new"] == 1


def test_evening_run_takes_up_to_five(monkeypatch):
    """Mak, 7 Dec: the 18:47 evening run adds up to 5 new stories; morning and afternoon runs 8."""
    import datetime as real
    from khmerasian import dedupe

    class Fake(real.datetime):
        hour_utc = 0

        @classmethod
        def now(cls, tz=None):
            return real.datetime(2026, 12, 7, cls.hour_utc, 47, tzinfo=real.timezone.utc)

    monkeypatch.setattr(real, "datetime", Fake)
    rc = {"new_per_run": 8, "new_per_run_evening": 5}
    Fake.hour_utc = 11          # 18:47 Cambodia
    assert dedupe.per_run(rc) == 5
    Fake.hour_utc = 7           # 14:47 Cambodia
    assert dedupe.per_run(rc) == 8
    Fake.hour_utc = 23          # 06:47 Cambodia
    assert dedupe.per_run(rc) == 8


def test_cambodian_province_keeps_story_9dec():
    # "India-backed" must not hide a Cambodian story about Pursat
    assert skip_reason("India-backed project declares Pursat village mine-free", CFG) is None
    assert skip_reason("Cases plateauing in parts of India but Omicron still surges", CFG) == "outside_region"


def test_bank_rate_lists_are_tips_9dec():
    assert skip_reason("Best Fixed Deposit Rates in Singapore [December 2026]: Up to 2.35% p.a.", CFG) == "financial_tips"
    assert skip_reason("Maybank Sees ASEAN-6 Growth Easing to 5% by 2027", CFG) is None


def test_cambodian_outlets_make_cambodian_story_9dec():
    from khmerasian.dedupe import region
    s = {"countries": [], "lang": "en", "title_en": "Supreme Council of Magistracy disciplines 17 judges",
         "refs": [{"source": "Khmer Times", "title": "Judicial council sanctions 17 judges"},
                  {"source": "The Star", "title": "Supreme Council of Magistracy disciplines 17 judges"},
                  {"source": "Phnom Penh Post", "title": "Supreme Council of Magistracy disciplines 17 judges"}]}
    assert region(s, CFG) == "cambodia"
    s["refs"] = [{"source": "Reuters", "title": "x"}, {"source": "Bloomberg", "title": "y"}]
    assert region(s, CFG) == "western"


def test_background_in_brackets_not_flagged_9dec():
    from khmerasian.brief import code_check
    refs = [{"source": "Reuters", "title": "GIC, LIC set to lead anchor investment in SoftBank-backed Oyo parent's IPO"}]
    ok = {"title_km": "", "title_en": "", "brief_km": "",
          "brief_en": "GIC (Singapore's state investment fund) and LIC (India's state life-insurance company) will lead it."}
    assert code_check(ok, refs) == []
    bad = dict(ok, brief_en="GIC and LIC will lead it, Temasek said.")
    assert any("Temasek" in p for p in code_check(bad, refs))


def test_country_names_are_not_made_up_names_9dec():
    from khmerasian.brief import code_check
    refs = [{"source": "Reuters", "title": "Vietnam seeks US trade deal"}]
    b = {"title_km": "", "title_en": "", "brief_km": "", "brief_en": "Vietnam wants a trade deal with the United States."}
    assert code_check(b, refs) == []
    b["brief_en"] = "Vietnam wants a trade deal with the United States, Goldman said."
    assert any("Goldman" in p for p in code_check(b, refs))


def test_watch_series_stops_at_unreleased_episode_9dec(monkeypatch):
    from khmerasian import watch
    monkeypatch.setattr(watch, "playable_here", lambda vid: True)
    eps = {str(i): {"id": f"v{i}", "title": f"Tiger Cubs EP{i}"} for i in range(1, 14)}
    state = {"TVB|tiger": {"channel": "TVB Cambodia", "title": "Tiger Cubs", "episodes": eps, "khmer_made": False}}
    cfg = {"watch": {"min_episodes": 3, "channels": [{"name": "TVB Cambodia"}]}}
    assert len(watch.series_picks(cfg, state)[0]["episodes"]) == 13
    assert watch.series_picks(cfg, state, {"v2"}) == []          # EP2 is a Premiere next week: not shown
    assert len(watch.series_picks(cfg, state, {"v9"})[0]["episodes"]) == 8


def test_hollywood_first_and_archive_classics_9dec(monkeypatch):
    import io
    import json as _j
    from khmerasian import watch
    films = [{"id": "kor1", "title": "Korean film", "link": "https://youtu.be/kor1", "channel": "KFA", "kind": "film",
              "khmer_made": False, "episode": True, "published": "2026-12-08T00:00:00Z", "rank": 2},
             {"id": "ia1", "title": "His Girl Friday (1940)", "link": "https://archive.org/details/ia1", "channel": "IA",
              "kind": "film", "khmer_made": False, "episode": True, "published": None, "rank": 1, "host": "archive"}]
    assert watch.choose(films, 1, [])[0]["id"] == "ia1"            # Hollywood classic before the Korean film
    docs = {"response": {"docs": [{"identifier": "his_girl_friday_1940", "title": "His Girl Friday", "downloads": 9}]}}
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(_j.dumps(docs).encode()))
    cfg = {"watch": {"classics": [{"title": "His Girl Friday", "year": 1940}]}}
    got = watch.archive_classics(cfg, [], playable=lambda i: True)
    assert got[0]["id"] == "his_girl_friday_1940" and got[0]["host"] == "archive" and got[0]["audio"] == "en"
    assert watch.archive_classics(cfg, ["his_girl_friday_1940"], playable=lambda i: True) == []   # each classic shown once


def test_archive_full_film_only_9dec(monkeypatch):
    import io
    import json as _j
    from khmerasian import watch
    docs = {"response": {"docs": [
        {"identifier": "safety-last-1923-silent-film-noir-comedy-short", "title": "Safety Last!", "downloads": 99},
        {"identifier": "safety_last_clip", "title": "Safety Last! (1923)", "downloads": 50, "runtime": "0:12:00"},
        {"identifier": "SafetyLast1923", "title": "Safety Last!", "downloads": 9, "runtime": "1:13:05"}]}}
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(_j.dumps(docs).encode()))
    got = watch.archive_classics({"watch": {"classics": [{"title": "Safety Last!", "year": 1923}]}}, [], playable=lambda i: True)
    assert got[0]["id"] == "SafetyLast1923"


def test_code_check_false_alarms_11_dec():
    """11 Dec: spelled-out short forms, numbers in background brackets, Khmer decimal comma, ordinals."""
    from khmerasian.brief import code_check
    R = lambda t: [{"source": "Reuters", "title": t, "summary": ""}]
    g = dict(title_km="ក", title_en="X", brief_km="ក។")
    assert code_check(dict(g, brief_en="Cambodia's Ministry of Mines and Energy (MME) signed it."), R("MME signs deal")) == []
    assert code_check(dict(g, brief_en="The Federal Reserve held rates."), R("Fed holds rates")) == []
    assert code_check(dict(g, brief_en="The US Department of Agriculture acts."), R("USDA expands exports")) == []
    assert code_check(dict(g, brief_en="It cut.", brief_km="AMRO (ASEAN+3) កាត់។"), R("AMRO cuts forecast")) == []
    assert code_check(dict(g, brief_en="It came 8th."), R("Bank ranked eighth")) == []
    assert code_check(dict(g, brief_en="Claim.", brief_km="៧,៥ ពាន់លាន។"), R("$7.5 billion claim")) == []
    assert code_check(dict(g, brief_en="It said Goldman Sachs agreed."), R("Thailand raises fees")) != []
    assert code_check(dict(g, brief_en="Up 25%."), R("Exports up 20%")) == ["number 25 is not in the sources"]


def test_rewrite_edits_first_version_and_gets_all_problems(monkeypatch, tmp_path):
    """11 Dec: the first try gets the code check AND the AI check; the rewrite sees the first version to edit."""
    import khmerasian.brief as B
    monkeypatch.setattr(B, "FAILED", tmp_path / "f.json")
    prompts, checks = [], []
    def fake(model, key, prompt):
        prompts.append(prompt)
        return {"title_km": "ក", "title_en": "Rice", "brief_km": "ខ។", "brief_en": "Exports rose 99%." if len(prompts) == 1 else "Exports rose 20%."}
    monkeypatch.setattr(B, "_call", fake)
    monkeypatch.setattr(B, "ai_check", lambda *a: checks.append(1) or (["this highlights… is empty"] if len(checks) == 1 else []))
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    s = {"key": "c", "title": "Rice exports rise 20%", "refs": [{"source": "KT", "title": "Rice exports rise 20%"}]}
    assert B.add_briefs([s], {}, []) == 1
    assert "number 99" in prompts[1] and "this highlights" in prompts[1] and "First version:" in prompts[1]
    assert "Exports rose 99%." in prompts[1] and "never predict" in prompts[0]


def test_spelled_out_after_another_word_12_dec():
    from khmerasian.brief import code_check
    R = lambda t: [{"source": "Reuters", "title": t, "summary": ""}]
    g = dict(title_km="ក", title_en="X", brief_km="ក។")
    assert code_check(dict(g, brief_en="The ASEAN-China Greater Bay Area forum met."), R("ASEAN-China GBA forum held in Shenzhen")) == []


def test_youtube_views_are_read_and_give_a_small_second_signal():
    """22 Dec (Mak): «📺 មាននៅលើ YouTube» — views from the TV channels' feed rank a story a bit higher; never counts as an outlet."""
    xml = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"
    xmlns:media="http://search.yahoo.com/mrss/">
    <entry><yt:videoId>abc123</yt:videoId><title>Cambodia rice exports rise sharply this year</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v=abc123"/><published>%s</published>
    <media:group><media:community><media:statistics views="250000"/></media:community></media:group></entry></feed>""" % NOW.isoformat()
    yt = parse_youtube({"name": "BTV News Global", "outlet": "BTV", "lang": "en"}, xml)
    assert yt[0]["views"] == 250000
    news = [item("Cambodia rice exports rise sharply this year, ministry says", "Khmer Times", "https://khmertimeskh.com/r1"),
            item("Cambodia's rice exports rise sharply this year", "Phnom Penh Post", "https://phnompenhpost.com/r2")]
    without = [s for s in rank(CFG, news)["lists"]["en"] if "rice" in s["title"].lower()][0]
    with_yt = [s for s in rank(CFG, news + yt)["lists"]["en"] if "rice" in s["title"].lower()][0]
    assert with_yt["youtube"]["views"] == 250000 and "abc123" in with_yt["youtube"]["link"]
    assert with_yt["heat"] > without["heat"]
