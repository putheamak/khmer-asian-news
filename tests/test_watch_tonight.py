"""17 Dec (Mak): Watch tonight follows TVB's YouTube page — tonight's Premiere is tonight's episode and the big pick
opens on it; regular series rotate after 4 nights; 3 regular slots really mean 3."""
from khmerasian import watch as W

CFG = {"watch": {"min_episodes": 3, "sections": {"series": 3}, "check_playable": False, "rotate_days": 4, "rest_days": 7,
                 "channels": [{"name": "TVB Cambodia", "audio": "km"}, {"name": "Hang Meas", "audio": "km"}, {"name": "KBS", "audio": "ko"}],
                 "pin": [{"channel": "TVB Cambodia", "words": "Tiger Cubs", "min_episodes": 1}]}}


def ser(ch, name, n, pre="", nights=None, khmer=False):
    s = {"channel": ch, "title": name, "khmer_made": khmer, "episodes": {str(i): {"id": f"{pre}{name[:3]}{i}", "title": f"{name} {i:02d}/13",
                                                                                    "published": f"2026-12-{min(i, 28):02d}T12:00:00Z"} for i in range(1, n + 1)}}
    if nights:
        s["nights"] = nights
    return s


def test_tonights_premiere_counts_and_big_pick_opens_on_it(monkeypatch):
    W.REL.clear(); W.TONIGHT.clear()
    st = {"TVB|tiger": ser("TVB Cambodia", "Tiger Cubs", 5)}
    # Episodes 1–4 out on 15–16 Dec, Episode 5 premieres today 18:00 Cambodia time (11:00 UTC)
    for i, day in enumerate(["15", "15", "16", "16"], 1):
        W.REL[f"Tig{i}"] = f"2026-12-{day}T11:00:00Z"
    W.REL["Tig5"] = "2026-12-17T11:00:00Z"; W.TONIGHT.add("Tig5")
    p = W.series_picks(CFG, st, set(), "2026-12-17")[0]
    assert [e["n"] for e in p["episodes"]] == [1, 2, 3, 4, 5] and p["start"] == 5
    assert p["link"].endswith("Tig5") and p["published"] == "2026-12-17T11:00:00Z"


def test_premiere_after_tonights_opening_still_waits(monkeypatch):
    W.REL.clear(); W.TONIGHT.clear()
    opens = W.tonight_opens({"watch": {"opens": "19:00"}}, W.datetime(2026, 12, 17, 10, 0, tzinfo=W.KH))
    assert opens == "2026-12-17T12:00:00+00:00"
    # the YouTube answer for an upcoming Premiere at 20:00 (13:00 UTC) is "not out tonight"; at 19:00 it is tonight's
    items = [{"id": "late", "snippet": {"liveBroadcastContent": "upcoming"}, "liveStreamingDetails": {"scheduledStartTime": "2026-12-17T13:00:00Z"}},
             {"id": "ontime", "snippet": {"liveBroadcastContent": "upcoming"}, "liveStreamingDetails": {"scheduledStartTime": "2026-12-17T12:00:00Z"}}]

    class R:
        def __init__(self, d): self.d = d
        def read(self): return W.json.dumps({"items": items}).encode()
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setenv("YOUTUBE_API_KEY", "k")
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: R(items))
    assert W.blocked_in("KH", ["late", "ontime"], opens) == {"late"}
    assert W.TONIGHT == {"ontime"}


def test_three_regular_slots_mean_three():
    W.REL.clear(); W.TONIGHT.clear()
    st = {"a": ser("TVB Cambodia", "Alpha", 5), "b": ser("Hang Meas", "Beta", 5, khmer=True), "c": ser("KBS", "Gamma", 5),
          "d": ser("TVB Cambodia", "Delta", 4), "z": ser("KBS", "Zclip", 1)}    # a 1-episode clip checked last used to cut it to 1
    assert len(W.series_picks(CFG, st, set(), "2026-12-17")) == 3


def test_rotation_after_four_nights():
    W.REL.clear(); W.TONIGHT.clear()
    four = ["2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16"]
    st = {"old": ser("Hang Meas", "Old Khmer", 14, khmer=True, nights=four), "new": ser("Hang Meas", "New Khmer", 19, khmer=True)}
    cfg = {"watch": dict(CFG["watch"], sections={"series": 1})}
    assert W.series_picks(cfg, st, set(), "2026-12-17")[0]["title"] == "New Khmer"       # rests 7 days
    assert W.rest_until(four, 4, 7) == "2026-12-23"
    assert W.rest_until(four[1:], 4, 7) == ""                                          # 3 nights: not yet
    st2 = {"keep": ser("Hang Meas", "Keep", 9, khmer=True, nights=["2026-12-15", "2026-12-16"]), "other": ser("Hang Meas", "Other", 9, khmer=True)}
    assert W.series_picks(cfg, st2, set(), "2026-12-17")[0]["title"] == "Keep"          # night 3: keeps its place


def test_classic_film_shown_once_whatever_the_copy():
    cfg = {"watch": {"classics": [{"title": "His Girl Friday", "year": 1940}]}}
    assert W.archive_classics(cfg, ["classic:His Girl Friday (1940)"], playable=lambda i: True) == []   # no Archive search at all


def test_a_second_run_the_same_day_keeps_tonights_picks():
    W.REL.clear(); W.TONIGHT.clear()
    cfg = {"watch": dict(CFG["watch"], sections={"series": 1})}
    st = {"a": ser("Hang Meas", "Picked", 9, khmer=True, nights=["2026-12-17"]), "b": ser("Hang Meas", "Fresh", 9, khmer=True)}
    assert W.series_picks(cfg, st, set(), "2026-12-17")[0]["title"] == "Picked"


def test_a_rerun_keeps_tonights_classic(monkeypatch):
    class R:
        def __init__(self, *a, **k): pass
        def read(self): return W.json.dumps({"response": {"docs": [{"identifier": "copy2", "title": "Penny Serenade", "runtime": "120 min"}]}}).encode()
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr("urllib.request.urlopen", R)
    cfg = {"watch": {"classics": [{"title": "Penny Serenade", "year": 1941}]}}
    shown = ["copy1", "classic:Penny Serenade (1941)"]
    assert W.archive_classics(cfg, shown, playable=lambda i: True) == []
    assert W.archive_classics(cfg, shown, playable=lambda i: True, keep={"Penny Serenade (1941)"})[0]["id"] == "copy2"


def test_removed_episode_is_replaced_by_the_new_upload(tmp_path, monkeypatch):
    """23 Dec: Tiger Cubs stuck at Ep 11 — Ep 12 was removed on YouTube and its first link was kept for ever."""
    from khmerasian import watch
    monkeypatch.setattr(watch, "STATE", tmp_path / "s.json")
    t = "[ENG SUB] បេសកកម្មក្រុមខ្លាហោះ [{:02d}/13] Tiger Cubs | TVB Cambodia Drama"
    key = "TVB Cambodia|" + watch.series(t.format(12))
    state = {key: {"title": "Tiger Cubs", "episodes": {str(n): {"id": f"old{n:08d}", "title": t.format(n)} for n in (11, 12)}}}
    item = lambda n, vid: {"channel": "TVB Cambodia", "title": t.format(n), "link": f"https://www.youtube.com/watch?v={vid}", "published": "2026-12-22"}  # noqa: E731
    done = watch.replace_gone(state, [item(11, "newer000011"), item(12, "old00000012"), item(12, "new00000012")], {"old00000012"})
    assert len(done) == 1 and state[key]["episodes"]["12"]["id"] == "new00000012"
    assert state[key]["episodes"]["11"]["id"] == "old00000011"          # a video that still plays is never swapped


def test_refused_reasons():
    from khmerasian.watch import refused
    assert refused({"contentDetails": {"regionRestriction": {"blocked": ["KH"]}}}, "KH").startswith("blocked")
    assert refused({"status": {"embeddable": False}}, "KH") and not refused({"status": {"embeddable": True}}, "KH")
