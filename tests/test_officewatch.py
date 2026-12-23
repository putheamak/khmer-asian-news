"""23 Dec (Mak): the daily alert about passports, visas and fees — right posts only, once, never lost."""
import re

import yaml

from khmerasian import officewatch as ow

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
W = CFG["office_watch"]
FOOT = "<br/>👉ផេកអគ្គនាយកដ្ឋានអត្តសញ្ញាណកម្ម ⏬<br/>-Join Telegram https://t.me/GDI_service_news<br/>-ដើម្បីសាកសួរព័ត៌មាន រៀងរាល់ម៉ោងធ្វើការ ដោយឥតគិតថ្លៃ☎1271 លិខិតឆ្លងដែន"


def post(i, text):
    return (f'<div class="tgme_widget_message_wrap js"><div data-post="GDI_service_news/{i}"><div class="tgme_widget_message_text js" dir="auto">'
            f'{text}{FOOT}</div><time datetime="2026-12-{10 + i % 15:02d}T01:00:00+00:00"></time></div></div>')


ACT = "ឯកឧត្តម អគ្គនាយករង អញ្ជើញចុះពិនិត្យការផ្តល់សេវាលិខិតឆ្លងដែន នៅខេត្តសៀមរាប"
FEE = "ការកែប្រែថ្លៃសេវាលិខិតឆ្លងដែនធម្មតា ចាប់ពីថ្ងៃទី១ ខែមករា"


def test_footer_and_ceremonies_are_not_news():
    assert ow.classify(ow.parse(post(1, ACT))[0]["text"], W) is None       # "free of charge" is only in the footer
    assert ow.classify(ow.parse(post(2, FEE))[0]["text"], W) == "fee"


def test_both_khmer_spellings():
    assert ow.classify("សូមជូនដំណឹងអំពីការដាក់ឲ្យដំណើរការទីស្នាក់ការផ្ដល់លិខិតឆ្លងដែន", W) == "place"
    assert ow.classify("ផ្អាកជាបណ្ដោះអាសន្ននូវការផ្ដល់សេវាអត្តសញ្ញាណកម្ម", W) == "pause"
    assert ow.classify("តម្លៃសាំងថ្លៃសេវាថ្មី", W) is None                    # not about a watched service


def fake(n, fees):
    def get(url):
        m = re.search(r"before=(\d+)", url)
        top = int(m[1]) - 1 if m else n
        return "".join(post(i, FEE if i in fees else ACT) for i in range(max(1, top - 19), top + 1))
    return get


def test_sent_once_and_busy_days_are_read_in_full(tmp_path, monkeypatch):
    monkeypatch.setattr(ow, "STATE", tmp_path / "s.json"); monkeypatch.setattr(ow, "REPORT", tmp_path / "r.md")
    sent = []
    ok = lambda t: sent.append(t) or True  # noqa: E731
    assert len(ow.run(CFG, fake(30, {25}), lambda f: [], ok)) == 1
    assert ow.ran_today() and "t.me/GDI_service_news/25" in sent[0]
    assert ow.run(CFG, fake(30, {25}), lambda f: [], ok) == [] and len(sent) == 1
    got = ow.run(CFG, fake(100, {25, 35, 95}), lambda f: [], ok)            # 70 new posts: more than one page
    assert [g["link"].rsplit("/", 1)[1] for g in got] in (["35", "95"], ["95", "35"])


def test_not_delivered_is_tried_again(tmp_path, monkeypatch):
    monkeypatch.setattr(ow, "STATE", tmp_path / "s.json"); monkeypatch.setattr(ow, "REPORT", tmp_path / "r.md")
    assert len(ow.run(CFG, fake(30, {25}), lambda f: [], lambda t: False)) == 1
    assert not ow.ran_today()
    assert len(ow.run(CFG, fake(30, {25}), lambda f: [], lambda t: True)) == 1


def test_news_needs_the_subject_in_the_headline(tmp_path, monkeypatch):
    monkeypatch.setattr(ow, "STATE", tmp_path / "s.json"); monkeypatch.setattr(ow, "REPORT", tmp_path / "r.md")
    item = lambda i, t: {"id": i, "title": t, "source": "X", "link": "https://x/" + i, "published": "2026-12-22T00:00:00+00:00"}  # noqa: E731
    news = lambda f: [item("a", "Cambodia cuts passport fee"), item("b", "Cambodia rice exports rise")]  # noqa: E731
    got = ow.run(CFG, fake(30, set()), news, lambda t: True)
    assert [g["title"] for g in got] == ["Cambodia cuts passport fee"]


def test_history_reads_back_and_words_broken_by_bold_still_match():
    out = ow.search(CFG, fake(50, {3}), pages=9, wait=0)
    assert "50 posts read" in out and "GDI_service_news/3" in out and "1 match" in out
    assert ow.classify("កម្ រ ៃសេវា លិខិតឆ្លងដែន", W) == "fee"


def test_daily_visit_reports_are_quiet_but_pauses_and_drafts_are_not():
    visit = "ខេត្តព្រៃវែង៖ នៅថ្ងៃសៅរ៍ សកម្មភាពជំនាញអត្តសញ្ញាណកម្ម បានបំពេញបែបបទផ្តល់អត្តសញ្ញាណបណ្ណសញ្ជាតិខ្មែរ កម្រៃសេវា ឥតគិតថ្លៃ"
    assert ow.classify(visit, W) is None
    assert ow.classify("សេចក្តីជូនដំណឹង ស្តីពីការផ្អាកការផ្តល់សេវាអត្តសញ្ញាណកម្ម រយៈពេល១ថ្ងៃ", W) == "pause"
    assert ow.classify("កិច្ចប្រជុំពិនិត្យសេចក្តីព្រាងអនុក្រឹត្យស្តីពីលិខិតឆ្លងដែនធម្មតា", W) == "rule"


def test_a_page_of_photos_does_not_end_the_reading():
    photo = '<div class="tgme_widget_message_wrap js"><div data-post="GDI_service_news/{}"></div></div>'
    pages = {None: "".join(photo.format(i) for i in range(41, 61)), "41": post(40, FEE) + post(21, ACT)}
    get = lambda u: pages.get(u.split("before=")[1] if "before=" in u else None, "")  # noqa: E731
    assert [p["id"] for p in ow.read_channel("GDI_service_news", 20, get)] == [40, 21]
