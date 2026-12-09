from khmerasian.watch import archive_playable


def meta(**kw):
    base = {"metadata": {"identifier": "x"}, "files": [{"name": "film.mp4", "format": "h.264", "length": "3900"}]}
    base.update(kw)
    return lambda url: base


def test_full_mp4_plays():
    assert archive_playable("x", meta())


def test_no_browser_video_does_not_play():
    assert not archive_playable("x", meta(files=[{"name": "film.avi", "format": "Cinepack", "length": "3900"}]))


def test_short_clip_does_not_play():
    assert not archive_playable("x", meta(files=[{"name": "clip.mp4", "format": "h.264", "length": "300"}]))


def test_dark_or_restricted_does_not_play():
    assert not archive_playable("x", meta(is_dark=True))
    assert not archive_playable("x", meta(metadata={"access-restricted-item": "true"}))


def test_unreachable_does_not_play():
    def boom(url):
        raise OSError("down")
    assert not archive_playable("x", boom)


def test_dead_copy_is_skipped_for_the_next_playable_one(monkeypatch):
    import io, json
    from khmerasian import watch
    docs = [{"identifier": "MyMovie_20190318", "title": "Sherlock Jr.", "runtime": "45:00"},
            {"identifier": "SherlockJr1924", "title": "Sherlock Jr.", "runtime": "44:00"}]
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(json.dumps({"response": {"docs": docs}}).encode()))
    cfg = {"watch": {"classics": [{"title": "Sherlock Jr.", "year": 1924}]}}
    got = watch.archive_classics(cfg, [], playable=lambda i: i != "MyMovie_20190318")
    assert got[0]["id"] == "SherlockJr1924"
    assert watch.archive_classics(cfg, [], playable=lambda i: False) == []


def test_lighter_thinking_for_writing_and_checking(monkeypatch):
    import json
    from khmerasian import brief
    sent = []
    class R:
        def __init__(self, b): self.b = b
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps({"ok": True, "problems": []})}]}}]}).encode()
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=60: (sent.append(json.loads(req.data)), R(req))[1])
    brief.set_thinking({"thinking": {"write": "medium", "check": "medium"}})
    brief.ai_check("gemini-3.6-flash", "k", "items", {"title_km": "a", "title_en": "b", "brief_km": "c", "brief_en": "d"}, "")
    assert sent[-1]["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "medium"}
    brief.ai_check("gemini-2.5-flash", "k", "items", {"title_km": "a", "title_en": "b", "brief_km": "c", "brief_en": "d"}, "")
    assert sent[-1]["generationConfig"]["thinkingConfig"] == {"thinkingBudget": 2048}
    brief.set_thinking({})
    brief.ai_check("gemini-3.6-flash", "k", "items", {"title_km": "a", "title_en": "b", "brief_km": "c", "brief_en": "d"}, "")
    assert "thinkingConfig" not in sent[-1]["generationConfig"]


def test_weak_sources_do_not_count():
    from khmerasian.radar import real_outlets
    cfg = {"weak_sources": ["wisevoter", "journalarta", "magzter"], "owners": {}}
    ref = lambda s, l: {"source": s, "link": l, "title": "x"}
    assert real_outlets([ref("JournalArta", "https://journalarta.com/a"), ref("Wisevoter", "https://wisevoter.com/b")], cfg) == 0
    assert real_outlets([ref("The Straits Times", "https://straitstimes.com/a"), ref("Magzter", "https://magzter.com/b")], cfg) == 1
    assert real_outlets([ref("The Straits Times", "https://straitstimes.com/a"), ref("CNA", "https://cna.asia/b")], cfg) == 2


def test_critical_single_source_needs_strong_outlet_and_critical_subject():
    from khmerasian.radar import is_critical
    cfg = {"radar": {"critical_single": {"enabled": True, "sources": ["reuters"], "keywords": ["flood", "scam", "ទឹកជំនន់"]},
                     "trusted_single": ["CNA"]}, "official_outlets": ["tvk"], "owners": {"tvk": ["tvk"]}}
    st = lambda title: {"title": title, "sensitive": False, "refs": [{"title": title}]}
    lead = lambda src, link: {"source": src, "link": link}
    assert is_critical(st("Flash flood warning for Kampot"), lead("Reuters", "https://reuters.com/x"), cfg)
    assert is_critical(st("ការព្រមានពីទឹកជំនន់"), lead("TVK", "https://tvk.gov.kh/x"), cfg)          # state media
    assert not is_critical(st("Flash flood warning for Kampot"), lead("Small Blog", "https://blog.example/x"), cfg)  # weak outlet
    assert not is_critical(st("New mall opens in Phnom Penh"), lead("Reuters", "https://reuters.com/x"), cfg)   # not critical
    assert not is_critical({**st("Flood near the border"), "sensitive": True}, lead("Reuters", "https://reuters.com/x"), cfg)
    cfg["radar"]["critical_single"]["enabled"] = False
    assert not is_critical(st("Flash flood warning"), lead("Reuters", "https://reuters.com/x"), cfg)
