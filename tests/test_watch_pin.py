"""Pinned series (Mak, 15 Dec): TVB Tiger Cubs gets one MORE slot, from Episode 1, still only in order."""
from khmerasian import watch as W

CFG = {"watch": {"min_episodes": 3, "sections": {"series": 1}, "check_playable": False,
                 "channels": [{"name": "TVB Cambodia"}, {"name": "KOOL"}],
                 "pin": [{"channel": "TVB Cambodia", "words": "Tiger Cubs|បេសកកម្មក្រុមខ្លាហោះ", "min_episodes": 1}]}}


def ep(i, t):
    return {"id": f"v{t[:3]}{i}", "title": f"[ENG SUB] បេសកកម្មក្រុមខ្លាហោះ [{i:02d}/13] {t}"}


def test_pinned_series_is_one_more_slot_from_episode_1():
    state = {
        "TVB Cambodia|tiger": {"channel": "TVB Cambodia", "title": "", "episodes": {"1": ep(1, "Tiger Cubs"), "2": ep(2, "Tiger Cubs"), "4": ep(4, "Tiger Cubs")}},
        "KOOL|other": {"channel": "KOOL", "title": "Other", "episodes": {str(i): {"id": f"k{i}", "title": f"EP{i}"} for i in (1, 2, 3)}},
    }
    picks = W.series_picks(CFG, state)
    assert [p["channel"] for p in picks] == ["TVB Cambodia", "KOOL"]          # pinned first, plus the usual 1
    assert [e["n"] for e in picks[0]["episodes"]] == [1, 2]                     # in order only: 4 waits for 3


def test_unpinned_still_needs_three_in_order():
    state = {"KOOL|short": {"channel": "KOOL", "title": "Short", "episodes": {"1": {"id": "a", "title": "EP1"}, "2": {"id": "b", "title": "EP2"}}}}
    assert W.series_picks(CFG, state) == []
