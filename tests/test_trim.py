"""28 Dec 2026 23:15 (Mak): a summary refused twice loses only the wrong detail and is checked again in full."""
import pytest
from khmerasian import brief as B

REFS = [{"source": "CNA", "title": "Singapore charges Megaspeed over Nvidia chips worth 390 million dollars on Monday", "summary": ""},
        {"source": "Reuters", "title": "Singapore firm Megaspeed charged with illegal transfer of Nvidia chips", "summary": ""}]
W = {"title_km": "សិង្ហបុរីចោទក្រុមហ៊ុន", "title_en": "Singapore charges Megaspeed",
     "brief_km": "សិង្ហបុរីបានចោទប្រកាន់ក្រុមហ៊ុន Megaspeed កាលពីថ្ងៃច័ន្ទ។ យោងតាមឯកសារតុលាការ បន្ទះឈីបមានតម្លៃ ៣៩០ លានដុល្លារ។ បន្ទះឈីបនេះផលិតដោយ Nvidia។ តុលាការនឹងជំនុំជម្រះនៅខែមករា។",
     "brief_en": "Singapore charged Megaspeed on Monday. The chips are worth 390 million dollars, according to court filings. The chips are made by Nvidia. The court will hear the case in January.",
     "photo_words": "none"}
GOOD = {"brief_km": W["brief_km"].replace("យោងតាមឯកសារតុលាការ ", "").replace(" តុលាការនឹងជំនុំជម្រះនៅខែមករា។", ""),
        "brief_en": W["brief_en"].replace(", according to court filings", "").replace(" The court will hear the case in January.", "")}


def run(monkeypatch, cut, check, trim=True, least=3):
    calls = []
    def post(model, key, prompt, task="write", light=False, level=None):
        calls.append(task)
        return dict(W) if task == "write" else dict(cut) if task == "trim" else check(prompt)
    monkeypatch.setattr(B, "_post", post)
    monkeypatch.setattr(B, "usage_today", lambda cfg: {"usd": 0})
    monkeypatch.setattr(B, "_load_failed", lambda: {})
    monkeypatch.setattr(B, "_save_failed", lambda d: None)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    s, rep = {"key": "k1", "title": "t", "refs": REFS}, []
    B.add_briefs([s], {"brief": {"trim": {"enabled": trim, "min_sentences": least}}}, rep)
    return s, rep, calls


def bad_filings(prompt):
    return {"ok": False, "problems": ["\"court filings\" is not in the sources"]} if "court filings" in prompt.split("SUMMARY:")[-1] else {"ok": True, "problems": []}


def test_only_the_wrong_detail_goes_and_the_check_runs_again(monkeypatch):
    s, rep, calls = run(monkeypatch, GOOD, bad_filings)
    assert s["brief_en"] == GOOD["brief_en"] and s["brief_km"] == GOOD["brief_km"] and s["checked"]
    assert calls == ["write", "check", "write", "check", "trim", "check"] and "cut out" in rep[0]


def test_a_cut_summary_that_fails_the_check_is_not_published(monkeypatch):
    s, rep, _ = run(monkeypatch, GOOD, lambda p: {"ok": False, "problems": ["still wrong"]})
    assert "brief_en" not in s and rep[0].startswith("❌")


def test_switched_off(monkeypatch):
    s, _, calls = run(monkeypatch, GOOD, bad_filings, trim=False)
    assert "brief_en" not in s and "trim" not in calls


@pytest.mark.parametrize("en,km", [
    (GOOD["brief_en"].replace("390", "400"), GOOD["brief_km"]),                                  # a word changed
    (GOOD["brief_en"] + " More is expected.", GOOD["brief_km"] + " នឹងមានបន្ថែម។"),                 # a sentence added
    ("The chips are made by Nvidia. Singapore charged Megaspeed on Monday. The chips are worth 390 million dollars.", GOOD["brief_km"]),   # moved
    ("Singapore charged Megaspeed on Monday. The chips are made by Nvidia.", GOOD["brief_km"]),   # the languages no longer match
    ("Singapore charged Megaspeed on Monday.", "សិង្ហបុរីបានចោទប្រកាន់ក្រុមហ៊ុន Megaspeed កាលពីថ្ងៃច័ន្ទ។"),       # too short
    ("", ""),
])
def test_anything_but_a_cut_is_refused(monkeypatch, en, km):
    s, _, calls = run(monkeypatch, {"brief_en": en, "brief_km": km}, bad_filings)
    assert "brief_en" not in s and calls[-1] == "trim"


def test_a_cut_never_makes_a_sentence_stronger():
    assert not B.only_cut("The minister did not approve the plan on Monday.", "The minister did approve the plan on Monday.", False)
    assert not B.only_cut("The new tax may start in January next year.", "The new tax start in January next year.", False)
    assert not B.only_cut("រដ្ឋមន្ត្រីមិនបានអនុម័តផែនការនេះទេ។", "រដ្ឋមន្ត្រីបានអនុម័តផែនការនេះទេ។", True)
    assert B.only_cut("Growth was 7.5 percent in 2026, helped by exports. Banks grew.", "Growth was 7.5 percent in 2026. Banks grew.", False)
