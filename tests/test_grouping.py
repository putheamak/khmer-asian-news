"""Grouping quality on real headlines of 3 Dec 2026, labelled by hand (tests/fixtures/grouping_2026-12-03.json)."""
import itertools
import json
from pathlib import Path

from khmerasian.common import load_config
from khmerasian.radar import group

CFG = load_config()
ITEMS = json.loads((Path(__file__).parent / "fixtures" / "grouping_2026-12-03.json").read_text(encoding="utf-8"))
UNSURE = {"flags", "pmvideo"}       # cut-off headlines that may well be about the same celebration


def _pairs():
    items = [dict(i, origin="rss", topics=[], countries=[], sensitive=False, published=None, media=None) for i in ITEMS]
    pred = {}
    for gi, g in enumerate(group(items, CFG)):
        for r in g["refs"]:
            pred[r["link"] + r["title"]] = gi
    for a, b in itertools.combinations(ITEMS, 2):
        yield a, b, pred[a["link"] + a["title"]] == pred[b["link"] + b["title"]]


def test_no_wrong_merges():
    wrong = [(a["title"][:40], b["title"][:40]) for a, b, same in _pairs()
             if same and a["cluster"] != b["cluster"] and not ({a["cluster"], b["cluster"]} & UNSURE)]
    assert wrong == []


def test_known_mistakes_fixed():
    by = {}
    for a, b, same in _pairs():
        by[(a["cluster"], b["cluster"])] = by.get((a["cluster"], b["cluster"]), False) or same
    assert not by.get(("laos", "indo")) and not by.get(("delta", "mas")) and not by.get(("aon", "vndc"))
    assert not by.get(("tourists", "fasmec")) and not by.get(("ppp", "kt_section"))


def test_finds_most_true_pairs():
    same_story = [same for a, b, same in _pairs() if a["cluster"] == b["cluster"]]
    assert sum(same_story) >= 30
