"""Option A (Mak, 14 Dec): one short background sentence that need not be in the sources, checked on its own."""
import pytest
from khmerasian import brief as B

REFS = [{"source": "CNA", "title": "PM Wong meets Finnish President Stubb ahead of G20 summit", "summary": ""},
        {"source": "Straits Times", "title": "Wong and Stubb hold talks before G20 summit", "summary": ""}]
W = {"title_km": "លោក វ៉ុង ជួបលោក ស្ទូប", "title_en": "Wong meets Stubb ahead of G20 summit",
     "brief_km": "លោក វ៉ុង បានជួបលោក ស្ទូប។ ពួកគេបានពិភាក្សាគ្នា មុនកិច្ចប្រជុំ G20។",
     "brief_en": "PM Wong met President Stubb. They held talks before the G20 summit.",
     "background_km": "G20 គឺជាក្រុមនៃសេដ្ឋកិច្ចធំៗទាំង ២០ របស់ពិភពលោក។",
     "background_en": "The G20 is the group of the world's 20 largest economies.", "photo_words": "none"}


def run(monkeypatch, check):
    calls = []
    def post(model, key, prompt, task="write", light=False, level=None):
        calls.append(task)
        return dict(W) if task == "write" else check(prompt)
    monkeypatch.setattr(B, "_post", post)
    monkeypatch.setattr(B, "usage_today", lambda cfg: {"usd": 0})
    monkeypatch.setattr(B, "_load_failed", lambda: {})
    monkeypatch.setattr(B, "_save_failed", lambda d: None)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    s = {"key": "k1", "title": "t", "refs": REFS}
    rep = []
    B.add_briefs([s], {"brief": {}}, rep)
    return s, rep, calls


def test_background_passes_and_goes_after_first_sentence(monkeypatch):
    seen = {}
    def check(prompt):
        seen["p"] = prompt
        return {"ok": True, "problems": []}
    s, rep, _ = run(monkeypatch, check)
    assert "background_en: The G20" in seen["p"]
    assert s["brief_en"] == "PM Wong met President Stubb. The G20 is the group of the world's 20 largest economies. They held talks before the G20 summit."
    assert s["brief_km"].startswith("លោក វ៉ុង បានជួបលោក ស្ទូប។ G20 គឺជា")
    assert s["bg_en"].startswith("The G20") and "background" in rep[0]
    # a later re-check sees the news and the background apart again
    b = B.without_background(s)
    assert b["brief_en"] == W["brief_en"] and b["background_en"] == W["background_en"]


def test_only_background_wrong_story_still_published_without_it(monkeypatch):
    s, rep, calls = run(monkeypatch, lambda p: {"ok": False, "problems": ["BACKGROUND: not certain"]})
    assert s["brief_en"] == W["brief_en"] and "bg_en" not in s and calls.count("write") == 1
    assert rep[0].startswith("✅")


def test_news_problem_still_fails_strictly(monkeypatch):
    s, rep, _ = run(monkeypatch, lambda p: {"ok": False, "problems": ["the date is not in the sources", "BACKGROUND: wrong"]})
    assert "brief_en" not in s and rep[0].startswith("❌")


@pytest.mark.parametrize("km,en,ok", [
    (W["background_km"], W["background_en"], True),
    ("", W["background_en"], False),                                       # both languages needed
    (W["background_km"], "The G20 is big. It meets every year.", False),   # one sentence only
    (W["background_km"], " ".join(["word"] * 31) + ".", False),            # short
])
def test_background_code_guards(km, en, ok):
    assert B.background_ok(km, en) is ok
