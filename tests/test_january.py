"""29 Dec 2026 (Mak): about 10 stories a day from 1 January; news from far away never takes a Cambodian place."""
from datetime import datetime
from khmerasian import brief
from khmerasian.common import load_config
from khmerasian.dedupe import region

CFG = load_config()


def test_target_by_date_and_run():
    at = lambda *a: brief.publish_target(CFG, datetime(*a))
    assert at(2026, 12, 31, 18, 50) is None
    assert at(2027, 1, 1, 6, 50) == at(2027, 1, 1, 14, 50) == 4
    assert at(2027, 1, 1, 18, 50) == at(2027, 1, 1, 20, 50) == 2


def test_regions_take_turns():
    st = [{"region": r, "n": i} for i, r in enumerate(["western"] * 3 + ["asia"] * 3 + ["cambodia"] * 3)]
    st.append({"region": "cambodia", "critical": True, "n": 99})
    got = brief.by_turns(st, CFG)
    assert got[0]["n"] == 99 and len(got) == 10
    first5 = [s["region"] for s in got[1:6]]
    assert (first5.count("cambodia"), first5.count("asia"), first5.count("western")) == (2, 2, 1)


def _run(monkeypatch, tmp_path, target):
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(brief, "publish_target", lambda cfg, now=None: target)
    monkeypatch.setattr(brief, "_load_failed", lambda: {})
    monkeypatch.setattr(brief, "_save_failed", lambda f: None)
    monkeypatch.setattr(brief, "usage_today", lambda cfg: {"usd": 0})
    monkeypatch.setattr(brief, "code_check", lambda *a: [])
    monkeypatch.setattr(brief, "ai_check", lambda *a: [])
    monkeypatch.setattr(brief, "_call", lambda *a, **k: calls.append(1) or {"title_km": "ក", "title_en": "a", "brief_km": "ក", "brief_en": "a"})
    st = [{"key": str(i), "title": "t", "region": "asia", "refs": [{"source": "a", "title": "t"}]} for i in range(8)]
    report = []
    return brief.add_briefs(st, CFG, report), len(calls), report


def test_run_stops_paying_at_the_target(monkeypatch, tmp_path):
    done, calls, report = _run(monkeypatch, tmp_path, 4)
    assert done == calls == 4 and any("🎯" in r for r in report)
    done, calls, report = _run(monkeypatch, tmp_path, None)
    assert done == calls == 8 and not any("🎯" in r for r in report)


def test_far_away_news_is_not_cambodian():
    tvk = lambda t: {"countries": [], "lang": "km", "title": t, "refs": [{"source": "TVK website", "title": t, "link": "https://www.tvk.gov.kh/news/1"}]}
    assert region(tvk("គ្រួសារជនជាតិស៊ូដង់ដែលបានភៀសខ្លួនចេញជាង១លាននាក់"), CFG) == "western"
    assert region(tvk("ACU ឃាត់ខ្លួនអភិបាលរងក្រុងបាវិតម្នាក់ ពាក់ព័ន្ធករណីជួលផ្ទះឲ្យជនជាតិចិន"), CFG) == "cambodia"
    assert region(tvk("ពិធីដង្ហែព្រះពុទ្ធរូប៩ព្រះអង្គ ពីមុខប្រាសាទអង្គរវត្ត"), CFG) == "cambodia"
    s = tvk("កម្ពុជាបញ្ជូនកងមួកខៀវទៅស៊ូដង់"); s["countries"] = ["cambodia"]
    assert region(s, CFG) == "cambodia"
