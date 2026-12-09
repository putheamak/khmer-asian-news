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
